from uuid import uuid4

import pytest
from models.usuario_model import Usuario
from tests.test_logout import iniciar_sesion
from services.seguridad import hash_refresh_token


def comprobar_sin_secretos(respuesta, secretos=()):
    texto = respuesta.text
    for secreto in secretos:
        assert secreto not in texto
    def recorrer(valor):
        if isinstance(valor, dict):
            assert not ({'contrasena', 'contrasena_hash', 'token_hash',
                         'password', 'jwt_secret_key', 'db_password',
                         'migration_db_password'} & {k.lower() for k in valor})
            for elemento in valor.values():
                recorrer(elemento)
        elif isinstance(valor, list):
            for elemento in valor:
                recorrer(elemento)
    recorrer(respuesta.json())


@pytest.mark.parametrize('ruta', ['/auth/registro', '/auth/login', '/auth/refresh'])
def test_campo_adicional_no_refleja_secreto(client, ruta):
    secreto = 'secreto-prueba-' + uuid4().hex
    datos = {'correo': 'prueba@example.com', 'contrasena': 'ClavePrueba123!'}
    if ruta == '/auth/registro':
        datos['nombre'] = 'Prueba'
    elif ruta == '/auth/refresh':
        datos = {'refresh_token': 'x' * 64}
    datos[secreto] = secreto
    r = client.post(ruta, json=datos)
    assert r.status_code == 422
    assert secreto not in r.text
    assert any(e['type'] == 'extra_forbidden' and e['loc'][-1] == 'campo_adicional'
               for e in r.json()['detail'])


def test_registro_no_expone_clave_real(client, db):
    clave = 'ClavePrueba-' + uuid4().hex
    r = client.post('/auth/registro', json={'nombre': 'Prueba privada',
                    'correo': f'{uuid4().hex}@example.com', 'contrasena': clave})
    assert r.status_code == 201
    usuario = db.get(Usuario, r.json()['id_usuario'])
    comprobar_sin_secretos(r, (clave, usuario.contrasena_hash))


def test_perfil_no_expone_hash_real(client, db, cliente):
    usuario = db.get(Usuario, cliente['id_usuario'])
    r = client.get('/auth/perfil', headers=cliente['headers'])
    assert r.status_code == 200
    comprobar_sin_secretos(r, (usuario.contrasena_hash, cliente['headers']['Authorization'].split()[1]))


@pytest.mark.parametrize('renovar', [False, True])
def test_respuesta_tokens_solo_campos_publicos(client, db, cliente, renovar):
    tokens = iniciar_sesion(client, cliente)
    if renovar:
        r = client.post('/auth/refresh', json={'refresh_token': tokens['refresh_token']})
        assert r.status_code == 200
        comprobar_sin_secretos(r, (tokens['refresh_token'], hash_refresh_token(tokens['refresh_token'])))
        tokens = r.json()
    assert set(tokens) == {'access_token', 'refresh_token', 'token_type', 'expires_in'}
    assert hash_refresh_token(tokens['refresh_token']) not in str(tokens)
    assert db.get(Usuario, cliente['id_usuario']).contrasena_hash not in str(tokens)


@pytest.mark.parametrize('administrativa', [False, True])
def test_reserva_no_expone_hash_cliente(client, db, cliente, propietario, reserva_confirmada, administrativa):
    reserva = reserva_confirmada
    if administrativa:
        ruta = f"/establecimientos/{reserva['id_establecimiento']}/reservas/admin/{reserva['id_reserva']}"
        headers = propietario['headers']
    else:
        ruta = f"/reservas/mis-reservas/{reserva['id_reserva']}"
        headers = cliente['headers']
    r = client.get(ruta, headers=headers)
    assert r.status_code == 200
    comprobar_sin_secretos(r, (db.get(Usuario, cliente['id_usuario']).contrasena_hash,))


def test_reserva_ajena_no_revela_codigo(client, cliente2, reserva_confirmada):
    reserva = reserva_confirmada
    r = client.get(f"/reservas/mis-reservas/{reserva['id_reserva']}", headers=cliente2['headers'])
    assert r.status_code == 404
    assert reserva['codigo_acceso'] not in r.text


def test_auditoria_no_revela_codigo_reserva(client, propietario, reserva_confirmada):
    reserva = reserva_confirmada
    r = client.get(f"/establecimientos/{reserva['id_establecimiento']}/auditoria", headers=propietario['headers'])
    assert r.status_code == 200
    assert r.json()['eventos']
    comprobar_sin_secretos(r, (reserva['codigo_acceso'],))


def test_refresh_invalido_no_refleja_valor(client):
    secreto = uuid4().hex + uuid4().hex
    r = client.post('/auth/refresh', json={'refresh_token': secreto})
    assert r.status_code == 401
    assert secreto not in r.text
