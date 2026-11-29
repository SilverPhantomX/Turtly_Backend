from uuid import uuid4

import pytest


@pytest.mark.parametrize('campo,valor', [
    ('activo', False), ('rol', 'propietario'),
    ('id_usuario', 1), ('contrasena_hash', 'valor-de-prueba'),
])
def test_registro_rechaza_atributos_internos(client, campo, valor):
    datos = {'nombre': 'Cuenta de prueba',
             'correo': f'test-{uuid4().hex}@example.com',
             'contrasena': 'TurtlyTest2026!'}
    respuesta = client.post('/auth/registro', json={**datos, campo: valor})
    assert respuesta.status_code == 422, respuesta.text
    control = client.post('/auth/registro', json=datos)
    assert control.status_code == 201, control.text
    assert control.json()['activo'] is True


@pytest.mark.parametrize('campo,valor', [('rol', 'administrador'), ('id_usuario', 1)])
def test_login_rechaza_atributos_ajenos(client, cliente, campo, valor):
    datos = {'correo': cliente['correo'], 'contrasena': 'TurtlyTest2026!'}
    respuesta = client.post('/auth/login', json={**datos, campo: valor})
    assert respuesta.status_code == 422, respuesta.text
    assert 'access_token' not in respuesta.json()
    assert client.post('/auth/login', json=datos).status_code == 200


@pytest.mark.parametrize('campo,valor', [
    ('publicado', True), ('activo', False), ('id_propietario', 1),
    ('id_establecimiento', 1),
])
def test_creacion_establecimiento_rechaza_atributos_internos(client, propietario, categoria, campo, valor):
    datos = {'id_categoria': categoria, 'nombre': f'Turtly Test {uuid4().hex[:8]}'}
    headers = propietario['headers']
    antes = client.get('/auth/mis-establecimientos', headers=headers)
    assert antes.status_code == 200, antes.text
    respuesta = client.post('/establecimientos', headers=headers, json={**datos, campo: valor})
    assert respuesta.status_code == 422, respuesta.text
    despues = client.get('/auth/mis-establecimientos', headers=headers)
    assert despues.status_code == 200, despues.text
    assert despues.json() == antes.json()
    control = client.post('/establecimientos', headers=headers, json=datos)
    assert control.status_code == 201, control.text
    assert control.json()['activo'] is True
    assert control.json()['publicado'] is False


@pytest.mark.parametrize('campo,valor', [('fecha_ingreso', '2026-01-01T12:00:00Z'), ('id_usuario_ingreso', 1), ('fecha_expiracion', '2030-01-01T12:00:00Z'), ('moneda', 'USD')])
def test_reserva_rechaza_atributos_adicionales(client, cliente, establecimiento_publicado, recurso, servicio, inicio_reserva, campo, valor):
    ruta = f"/establecimientos/{establecimiento_publicado['id_establecimiento']}/reservas"
    datos = {'id_servicio': servicio['id_servicio'], 'id_recurso': recurso['id_recurso'], 'fecha_inicio': inicio_reserva.isoformat(), 'cantidad_personas': 2}
    respuesta = client.post(ruta, headers=cliente['headers'], json={**datos, campo: valor})
    assert respuesta.status_code == 422, respuesta.text
    control = client.post(ruta, headers=cliente['headers'], json=datos)
    assert control.status_code == 201, control.text
    assert control.json()['id_usuario'] == cliente['id_usuario']
    assert control.json()['estado'] == 'Pendiente'
