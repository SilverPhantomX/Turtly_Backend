import pytest

from models.categoria_model import Categoria


def ruta(establecimiento, seccion):
    return f'/establecimientos/{establecimiento["id_establecimiento"]}/{seccion}'


def test_categorias_publicas_excluyen_inactivas(client, db, categoria):
    item = db.get(Categoria, categoria)
    r = client.get('/categorias')
    assert r.status_code == 200, r.text
    assert categoria in [c['id_categoria'] for c in r.json()]
    item.activo = False
    db.commit()
    r = client.get('/categorias')
    assert r.status_code == 200, r.text
    assert categoria not in [c['id_categoria'] for c in r.json()]


def test_consultar_categoria_activa(client, categoria):
    r = client.get(f'/categorias/{categoria}')
    assert r.status_code == 200, r.text
    assert r.json()['id_categoria'] == categoria


def test_consultar_categoria_inactiva(client, db, categoria):
    db.get(Categoria, categoria).activo = False
    db.commit()
    r = client.get(f'/categorias/{categoria}')
    assert r.status_code == 404, r.text


@pytest.mark.parametrize('campo', ['nombre', 'tipo', 'capacidad'])
def test_recurso_no_admite_nulos(client, propietario, establecimiento, recurso, campo):
    url = ruta(establecimiento, 'recursos') + f'/{recurso["id_recurso"]}'
    headers = propietario['headers']
    r = client.patch(url, headers=headers, json={campo: None})
    assert r.status_code == 422, r.text
    r = client.get(url, headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()[campo] == recurso[campo]


@pytest.mark.parametrize('campo', ['nombre', 'duracion_minutos', 'precio', 'moneda'])
def test_servicio_no_admite_nulos(client, propietario, establecimiento, servicio, campo):
    url = ruta(establecimiento, 'servicios') + f'/{servicio["id_servicio"]}'
    headers = propietario['headers']
    r = client.patch(url, headers=headers, json={campo: None})
    assert r.status_code == 422, r.text
    r = client.get(url, headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()[campo] == servicio[campo]


def test_conflicto_nombre_recurso(client, propietario, establecimiento, recurso):
    url = ruta(establecimiento, 'recursos')
    headers = propietario['headers']
    r = client.post(url, headers=headers, json={'nombre': recurso['nombre'], 'tipo': 'Sala', 'capacidad': 4})
    assert r.status_code == 409, r.text
    r = client.get(url, headers=headers)
    assert r.status_code == 200, r.text
    assert [x['id_recurso'] for x in r.json() if x['nombre'] == recurso['nombre']] == [recurso['id_recurso']]


def test_conflicto_nombre_servicio(client, propietario, establecimiento, servicio):
    url = ruta(establecimiento, 'servicios')
    headers = propietario['headers']
    r = client.post(url, headers=headers, json={'nombre': servicio['nombre']})
    assert r.status_code == 409, r.text
    r = client.get(url, headers=headers)
    assert r.status_code == 200, r.text
    assert [x['id_servicio'] for x in r.json() if x['nombre'] == servicio['nombre']] == [servicio['id_servicio']]


def test_recursos_masivos_conflicto_atomico(client, propietario, establecimiento, crear_recurso):
    existente = crear_recurso(nombre='Lote 2')
    url = ruta(establecimiento, 'recursos')
    headers = propietario['headers']
    r = client.post(url + '/masivo', headers=headers, json={'prefijo': 'Lote', 'tipo': 'Sala', 'cantidad': 3})
    assert r.status_code == 409, r.text
    r = client.get(url, headers=headers)
    assert r.status_code == 200, r.text
    assert [x['id_recurso'] for x in r.json()] == [existente['id_recurso']]


@pytest.mark.parametrize('campo', ['imagen_url', 'orden'])
def test_imagen_no_admite_nulos(client, propietario, establecimiento, imagen, campo):
    url = ruta(establecimiento, 'imagenes')
    headers = propietario['headers']
    r = client.patch(url + f'/{imagen["id_imagen"]}', headers=headers, json={campo: None})
    assert r.status_code == 422, r.text
    r = client.get(url + '/admin', headers=headers)
    assert r.status_code == 200, r.text
    actual = next(x for x in r.json() if x['id_imagen'] == imagen['id_imagen'])
    assert actual[campo] == imagen[campo]


def test_galeria_no_publicada(client, establecimiento, imagen):
    r = client.get(ruta(establecimiento, 'imagenes'))
    assert r.status_code == 404, r.text


def test_imagen_inactiva_no_puede_ser_portada(client, propietario, establecimiento, imagen):
    url = ruta(establecimiento, 'imagenes') + f'/{imagen["id_imagen"]}'
    headers = propietario['headers']
    r = client.patch(url + '/desactivar', headers=headers)
    assert r.status_code == 200, r.text
    r = client.patch(url + '/portada', headers=headers)
    assert r.status_code == 404, r.text
    r = client.get(ruta(establecimiento, 'imagenes') + '/admin', headers=headers, params={'incluir_inactivas': True})
    assert r.status_code == 200, r.text
    actual = next(x for x in r.json() if x['id_imagen'] == imagen['id_imagen'])
    assert actual['activo'] is False
    assert actual['es_portada'] is False


@pytest.mark.parametrize('seccion', ['recursos', 'servicios'])
def test_asociacion_rechaza_elemento_inactivo(client, propietario, establecimiento, recurso, servicio, seccion):
    headers = propietario['headers']
    identificador = recurso['id_recurso'] if seccion == 'recursos' else servicio['id_servicio']
    r = client.patch(ruta(establecimiento, seccion) + f'/{identificador}/desactivar', headers=headers)
    assert r.status_code == 200, r.text
    url = ruta(establecimiento, 'asociaciones')
    r = client.post(url, headers=headers, json={'id_recurso': recurso['id_recurso'], 'id_servicio': servicio['id_servicio']})
    assert r.status_code == 404, r.text
    r = client.get(url, headers=headers, params={'incluir_inactivas': True})
    assert r.status_code == 200, r.text
    assert r.json() == []


def test_asociaciones_masivas_sin_duplicados(client, propietario, establecimiento, recurso, servicio, crear_recurso, crear_servicio):
    otro_recurso = crear_recurso(nombre='Sala adicional')
    otro_servicio = crear_servicio(nombre='Servicio adicional')
    ids_r = [recurso['id_recurso'], otro_recurso['id_recurso']]
    ids_s = [servicio['id_servicio'], otro_servicio['id_servicio']]
    url = ruta(establecimiento, 'asociaciones')
    headers = propietario['headers']
    datos = {'ids_recursos': ids_r + ids_r[:1], 'ids_servicios': ids_s + ids_s[:1]}
    esperado = {(a, b) for a in ids_r for b in ids_s}
    for _ in range(2):
        r = client.post(url + '/masivo', headers=headers, json=datos)
        assert r.status_code == 200, r.text
        assert len(r.json()) == 4
        assert {(x['id_recurso'], x['id_servicio']) for x in r.json()} == esperado
    r = client.get(url, headers=headers)
    assert r.status_code == 200, r.text
    assert len(r.json()) == 4
    assert {(x['id_recurso'], x['id_servicio']) for x in r.json()} == esperado
