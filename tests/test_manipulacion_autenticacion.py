import base64
import json
from uuid import uuid4

import jwt
import pytest

from services.seguridad import ALGORITHM, SECRET_KEY


def token_de(usuario):
    return usuario['headers']['Authorization'].split()[1]


def payload_de(usuario):
    return jwt.decode(token_de(usuario), options={'verify_signature': False})


def firmar(payload):
    # Firma de prueba para aislar la validacion de claims y sesiones.
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def rechazar(client, token):
    respuesta = client.get('/auth/perfil', headers={'Authorization': f'Bearer {token}'})
    assert respuesta.status_code == 401
    assert respuesta.headers.get('WWW-Authenticate') == 'Bearer'


@pytest.mark.parametrize('campo', ['sub', 'sid'])
def test_payload_modificado_sin_refirmar(client, cliente, cliente2, campo):
    original = token_de(cliente)
    cabecera, _, firma = original.split('.')
    payload = payload_de(cliente)
    payload[campo] = payload_de(cliente2)[campo]
    segmento = base64.urlsafe_b64encode(json.dumps(payload, separators=(',', ':')).encode()).decode().rstrip('=')
    rechazar(client, f'{cabecera}.{segmento}.{firma}')
    assert client.get('/auth/perfil', headers=cliente['headers']).status_code == 200


@pytest.mark.parametrize('esquema', ['Basic', 'Digest', 'Token'])
def test_esquema_autorizacion_incorrecto(client, cliente, esquema):
    respuesta = client.get('/auth/perfil', headers={'Authorization': f'{esquema} {token_de(cliente)}'})
    assert respuesta.status_code == 401
    assert respuesta.headers.get('WWW-Authenticate') == 'Bearer'


@pytest.mark.parametrize('campo', ['sub', 'sid'])
def test_claim_firmado_no_coincide_con_sesion(client, cliente, cliente2, campo):
    payload = payload_de(cliente)
    payload[campo] = payload_de(cliente2)[campo]
    rechazar(client, firmar(payload))
    for usuario in (cliente, cliente2):
        respuesta = client.get('/auth/perfil', headers=usuario['headers'])
        assert respuesta.status_code == 200
        assert respuesta.json()['id_usuario'] == usuario['id_usuario']


@pytest.mark.parametrize('sid', [None, 42, [], 'no-es-uuid'], ids=['nulo', 'entero', 'lista', 'texto'])
def test_sid_tipo_o_formato_invalido(client, cliente, sid):
    payload = payload_de(cliente)
    payload['sid'] = sid
    rechazar(client, firmar(payload))


def test_sid_inexistente(client, cliente):
    payload = payload_de(cliente)
    payload['sid'] = str(uuid4())
    rechazar(client, firmar(payload))


@pytest.fixture
def par_tokens(client, cliente):
    respuesta = client.post('/auth/login', json={'correo': cliente['correo'], 'contrasena': 'TurtlyTest2026!'})
    assert respuesta.status_code == 200
    return respuesta.json()


def test_access_token_no_es_refresh(client, par_tokens):
    respuesta = client.post('/auth/refresh', json={'refresh_token': par_tokens['access_token']})
    assert respuesta.status_code in (401, 422)
    assert 'access_token' not in respuesta.json()
    assert 'refresh_token' not in respuesta.json()


def test_refresh_token_no_es_access(client, par_tokens):
    rechazar(client, par_tokens['refresh_token'])


def test_refresh_alterado_no_consume_original(client, par_tokens):
    original = par_tokens['refresh_token']
    alterado = ('A' if original[0] != 'A' else 'B') + original[1:]
    respuesta = client.post('/auth/refresh', json={'refresh_token': alterado})
    assert respuesta.status_code == 401
    respuesta = client.post('/auth/refresh', json={'refresh_token': original})
    assert respuesta.status_code == 200
    assert respuesta.json()['refresh_token'] != original


@pytest.mark.parametrize('campo', ['iat', 'nbf', 'exp'])
def test_claim_temporal_texto_numerico(client, cliente, campo):
    payload = payload_de(cliente)
    payload[campo] = str(payload[campo])
    rechazar(client, firmar(payload))
