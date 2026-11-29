from datetime import timedelta

import pytest
from fastapi import HTTPException

from models.usuario_model import Usuario
from services.personal_service import cambiar_rol_personal, validar_operador


@pytest.mark.parametrize('filtro, coincide', [
    ('id_recurso', True), ('id_recurso', False),
    ('id_servicio', True), ('id_servicio', False),
    ('fecha_desde', True), ('fecha_desde', False),
    ('fecha_hasta', True), ('fecha_hasta', False),
])
def test_admin_filtros_reserva(client, propietario, establecimiento_publicado,
                               reserva, fecha_reserva, filtro, coincide):
    if filtro.startswith('id_'):
        valor = reserva[filtro] if coincide else reserva[filtro] + 1
    else:
        fecha = fecha_reserva
        if not coincide:
            fecha += timedelta(days=1 if filtro == 'fecha_desde' else -1)
        valor = fecha.isoformat()
    ruta = f"/establecimientos/{establecimiento_publicado['id_establecimiento']}/reservas/admin"
    r = client.get(ruta, headers=propietario['headers'], params={filtro: valor})
    assert r.status_code == 200, r.text
    assert [x['id_reserva'] for x in r.json()] == ([reserva['id_reserva']] if coincide else [])


@pytest.mark.parametrize('params', [
    {'fecha_desde': '2030-01-02', 'fecha_hasta': '2030-01-01'},
    {'fecha_hasta': '9999-12-31'},
])
def test_admin_rango_invalido(client, propietario, establecimiento_publicado, params):
    ruta = f"/establecimientos/{establecimiento_publicado['id_establecimiento']}/reservas/admin"
    r = client.get(ruta, headers=propietario['headers'], params=params)
    assert r.status_code == 422, r.text


def test_admin_proximas_paginadas(client, propietario, establecimiento_publicado,
                                  reserva, crear_reserva, cliente2, inicio_reserva):
    segunda = crear_reserva(cliente2, inicio=inicio_reserva + timedelta(hours=1))
    assert segunda.status_code == 201, segunda.text
    ruta = f"/establecimientos/{establecimiento_publicado['id_establecimiento']}/reservas/admin"
    for offset, esperado in enumerate([reserva['id_reserva'], segunda.json()['id_reserva']]):
        r = client.get(ruta, headers=propietario['headers'],
                       params={'solo_proximas': True, 'limite': 1, 'desplazamiento': offset})
        assert r.status_code == 200, r.text
        assert [x['id_reserva'] for x in r.json()] == [esperado]


def test_personal_detalle_y_aislamiento(client, propietario, establecimiento, personal,
                                       cliente2, crear_establecimiento):
    miembro = personal['trabajador']['id_membresia']
    ruta = f"/establecimientos/{establecimiento['id_establecimiento']}/personal/{miembro}"
    r = client.get(ruta, headers=propietario['headers'])
    assert r.status_code == 200, r.text
    assert r.json()['id_membresia'] == miembro
    otro = crear_establecimiento(cliente2)
    r = client.get(f"/establecimientos/{otro['id_establecimiento']}/personal/{miembro}",
                   headers=cliente2['headers'])
    assert r.status_code == 404, r.text


def test_personal_inactivo_listado_y_duplicado(client, propietario, establecimiento, personal, trabajador):
    ruta = f"/establecimientos/{establecimiento['id_establecimiento']}/personal"
    miembro = personal['trabajador']['id_membresia']
    h = propietario['headers']
    r = client.patch(f'{ruta}/{miembro}/desactivar', headers=h)
    assert r.status_code == 200, r.text
    for incluir in (False, True):
        r = client.get(ruta, headers=h, params={'incluir_inactivos': incluir})
        assert r.status_code == 200, r.text
        assert any(x['id_membresia'] == miembro for x in r.json()) == incluir
    r = client.post(ruta, headers=h, json={'correo': trabajador['correo'], 'rol': 'trabajador'})
    assert r.status_code == 409, r.text
    assert 'reactivada' in r.json()['detail']
    r = client.patch(f'{ruta}/{miembro}/rol', headers=h, json={'rol': 'administrador'})
    assert r.status_code == 409, r.text


def test_personal_no_reactivar_cuenta_inactiva(client, db, propietario, establecimiento, personal, trabajador):
    ruta = f"/establecimientos/{establecimiento['id_establecimiento']}/personal/{personal['trabajador']['id_membresia']}"
    h = propietario['headers']
    r = client.patch(ruta + '/desactivar', headers=h)
    assert r.status_code == 200, r.text
    usuario = db.get(Usuario, trabajador['id_usuario'])
    usuario.activo = False
    db.commit()
    r = client.patch(ruta + '/reactivar', headers=h)
    assert r.status_code == 409, r.text
    r = client.get(ruta, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()['activo'] is False


@pytest.mark.parametrize('rol, esperado', [('administrador', 403), ('propietario', 422)])
def test_servicio_cambio_rol_defensa_interna(db, establecimiento, personal, request, rol, esperado):
    operador = request.getfixturevalue(rol)
    with pytest.raises(HTTPException) as exc:
        cambiar_rol_personal(db, establecimiento['id_establecimiento'], operador['id_usuario'],
                             personal['trabajador']['id_membresia'], 'propietario')
    assert exc.value.status_code == esperado


def test_servicio_operador_trabajador_denegado(db, establecimiento, personal, trabajador):
    with pytest.raises(HTTPException) as exc:
        validar_operador(db, establecimiento['id_establecimiento'], trabajador['id_usuario'])
    assert exc.value.status_code == 403
