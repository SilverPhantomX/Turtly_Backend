from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from fastapi import HTTPException

from services.limite_acceso_service import LimiteAcceso, limite_acceso


def test_cuota_y_reintento():
    tiempo = [0.0]
    limite = LimiteAcceso(limite=2, reloj=lambda: tiempo[0])
    limite.consumir(1)
    tiempo[0] = 10
    limite.consumir(1)
    with pytest.raises(HTTPException) as exc:
        limite.consumir(1)
    assert exc.value.status_code == 429
    assert exc.value.headers['Retry-After'] == '50'
    tiempo[0] = 60
    limite.consumir(1)
    with pytest.raises(HTTPException):
        limite.consumir(1)


def test_operadores_independientes():
    limite = LimiteAcceso(limite=1)
    limite.consumir(1)
    limite.consumir(2)
    with pytest.raises(HTTPException):
        limite.consumir(1)


def test_capacidad_acotada():
    tiempo = [0.0]
    limite = LimiteAcceso(max_operadores=1, reloj=lambda: tiempo[0])
    limite.consumir(1)
    with pytest.raises(HTTPException) as exc:
        limite.consumir(2)
    assert exc.value.status_code == 429
    tiempo[0] = 60
    limite.consumir(2)
    assert len(limite._intentos) == 1


def test_cuota_concurrente():
    limite = LimiteAcceso(limite=3)
    barrera = Barrier(8)
    def intento(_):
        barrera.wait(timeout=5)
        try:
            limite.consumir(1)
            return 200
        except HTTPException as exc:
            return exc.status_code
    with ThreadPoolExecutor(max_workers=8) as pool:
        resultados = list(pool.map(intento, range(8)))
    assert resultados.count(200) == 3
    assert resultados.count(429) == 5


@pytest.fixture
def cuota_limpia():
    limite_acceso.reiniciar()
    yield
    limite_acceso.reiniciar()


def ruta(establecimiento):
    return f"/establecimientos/{establecimiento['id_establecimiento']}/reservas/admin/verificar-codigo"


def enviar(client, establecimiento, usuario, codigo='0000000000'):
    return client.post(ruta(establecimiento), headers=usuario['headers'], json={'codigo_acceso': codigo})


def test_endpoint_limita_intentos(client, establecimiento, propietario, cuota_limpia):
    for _ in range(10):
        assert enviar(client, establecimiento, propietario).status_code == 404
    r = enviar(client, establecimiento, propietario)
    assert r.status_code == 429, r.text
    assert 1 <= int(r.headers['Retry-After']) <= 60
    assert '0000000000' not in r.text


def test_cuota_no_se_reinicia_al_cambiar_establecimiento(client, establecimiento, propietario, crear_establecimiento, cuota_limpia):
    otro = crear_establecimiento(propietario)
    for _ in range(10):
        assert enviar(client, establecimiento, propietario).status_code == 404
    assert enviar(client, otro, propietario).status_code == 429


def test_cuota_no_bloquea_otro_operador(client, establecimiento, propietario, administrador, personal, cuota_limpia):
    for _ in range(10):
        assert enviar(client, establecimiento, propietario).status_code == 404
    assert enviar(client, establecimiento, administrador).status_code == 404


def test_sin_permiso_no_consume_cuota(client, establecimiento, cliente, cuota_limpia):
    for _ in range(11):
        assert enviar(client, establecimiento, cliente).status_code == 403
    assert cliente['id_usuario'] not in limite_acceso._intentos


def test_cuota_expira_en_endpoint(client, establecimiento, propietario, cuota_limpia, monkeypatch):
    tiempo = [0.0]
    monkeypatch.setattr(limite_acceso, 'reloj', lambda: tiempo[0])
    for _ in range(10):
        assert enviar(client, establecimiento, propietario).status_code == 404
    assert enviar(client, establecimiento, propietario).status_code == 429
    tiempo[0] = 60.0
    assert enviar(client, establecimiento, propietario).status_code == 404
