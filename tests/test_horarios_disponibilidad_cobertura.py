from datetime import timedelta

import pytest


def ruta(est):
    return f'/establecimientos/{est["id_establecimiento"]}/horarios'


def datos_masivos(ids, dias=(1, 2)):
    return dict(ids_recursos=ids, dias_semana=list(dias),
                hora_apertura='09:00:00', hora_cierre='18:00:00')


def listar(client, propietario, establecimiento, **params):
    r = client.get(ruta(establecimiento), headers=propietario['headers'], params=params)
    assert r.status_code == 200, r.text
    return r.json()


def test_masivo_deduplica_y_persiste(client, propietario, establecimiento, recurso, crear_recurso):
    segundo = crear_recurso('Segunda sala')
    ids = [recurso['id_recurso'], segundo['id_recurso']]
    r = client.post(ruta(establecimiento) + '/masivo', headers=propietario['headers'],
                    json=datos_masivos(ids + ids[:1], (2, 1, 2)))
    assert r.status_code == 200, r.text
    assert len(r.json()) == 4
    assert {(h['id_recurso'], h['dia_semana']) for h in r.json()} == {(i, d) for i in ids for d in (1, 2)}
    assert {h['id_horario'] for h in listar(client, propietario, establecimiento)} == {h['id_horario'] for h in r.json()}


@pytest.mark.parametrize('cambios', [dict(dias_semana=[0]), dict(dias_semana=[8]), dict(ids_recursos=[0]), dict(hora_cierre='08:00:00'), dict(hora_apertura='09:00:00+00:00', hora_cierre='18:00:00+00:00')])
def test_masivo_rechaza_franja_invalida(client, propietario, establecimiento, recurso, cambios):
    datos = datos_masivos([recurso['id_recurso']]) | cambios
    r = client.post(ruta(establecimiento) + '/masivo', headers=propietario['headers'], json=datos)
    assert r.status_code == 422, r.text
    assert listar(client, propietario, establecimiento) == []


def test_masivo_conflicto_revierte_todo(client, propietario, establecimiento, recurso, crear_horario):
    existente = crear_horario(recurso['id_recurso'], dia=2, apertura='10:00:00', cierre='14:00:00')
    r = client.post(ruta(establecimiento) + '/masivo', headers=propietario['headers'], json=datos_masivos([recurso['id_recurso']]))
    assert r.status_code == 409, r.text
    assert [h['id_horario'] for h in listar(client, propietario, establecimiento)] == [existente['id_horario']]


def test_masivo_rechaza_recurso_ajeno(client, propietario, cliente, crear_establecimiento, establecimiento, recurso):
    otro = crear_establecimiento(cliente)
    r = client.post(f'/establecimientos/{otro["id_establecimiento"]}/recursos', headers=cliente['headers'], json=dict(nombre='Ajeno', tipo='Sala', capacidad=4))
    assert r.status_code == 201, r.text
    ids = [recurso['id_recurso'], r.json()['id_recurso']]
    r = client.post(ruta(establecimiento) + '/masivo', headers=propietario['headers'], json=datos_masivos(ids))
    assert r.status_code == 404, r.text
    assert listar(client, propietario, establecimiento) == []


def test_edicion_persiste(client, propietario, establecimiento, horario):
    r = client.patch(ruta(establecimiento) + f'/{horario["id_horario"]}', headers=propietario['headers'], json=dict(dia_semana=3, hora_apertura='10:00:00'))
    assert r.status_code == 200, r.text
    assert r.json()['dia_semana'] == 3
    assert r.json()['hora_apertura'] == '10:00:00'
    assert listar(client, propietario, establecimiento)[0] == r.json()


@pytest.mark.parametrize('cambios', [dict(hora_apertura=None), dict(hora_cierre='08:00:00')])
def test_edicion_invalida_no_modifica(client, propietario, establecimiento, horario, cambios):
    r = client.patch(ruta(establecimiento) + f'/{horario["id_horario"]}', headers=propietario['headers'], json=cambios)
    assert r.status_code == 422, r.text
    assert listar(client, propietario, establecimiento) == [horario]


def test_edicion_superpuesta(client, propietario, establecimiento, recurso, horario, crear_horario):
    otro = crear_horario(recurso['id_recurso'], dia=2)
    r = client.patch(ruta(establecimiento) + f'/{otro["id_horario"]}', headers=propietario['headers'], json=dict(dia_semana=1))
    assert r.status_code == 409, r.text
    assert listar(client, propietario, establecimiento) == [horario, otro]


def test_edicion_horario_ajeno(client, propietario, cliente, crear_establecimiento, establecimiento, horario):
    otro = crear_establecimiento(cliente)
    r = client.patch(ruta(otro) + f'/{horario["id_horario"]}', headers=cliente['headers'], json=dict(dia_semana=3))
    assert r.status_code == 404, r.text
    assert listar(client, propietario, establecimiento) == [horario]


def test_edicion_inactivo_y_reactivacion_por_franja(client, propietario, establecimiento, horario, recurso, crear_horario):
    base = ruta(establecimiento) + f'/{horario["id_horario"]}'
    r = client.patch(base + '/desactivar', headers=propietario['headers'])
    assert r.status_code == 200, r.text
    assert listar(client, propietario, establecimiento) == []
    assert listar(client, propietario, establecimiento, incluir_inactivos=True)[0]['activo'] is False
    r = client.patch(base, headers=propietario['headers'], json=dict(dia_semana=3))
    assert r.status_code == 409, r.text
    nuevo = crear_horario(recurso['id_recurso'])
    assert nuevo['id_horario'] == horario['id_horario'] and nuevo['activo'] is True


def test_edicion_protege_reserva(client, propietario, establecimiento_publicado, recurso, reserva):
    h, = listar(client, propietario, establecimiento_publicado, id_recurso=recurso['id_recurso'])
    r = client.patch(ruta(establecimiento_publicado) + f'/{h["id_horario"]}', headers=propietario['headers'], json=dict(hora_apertura='12:00:00'))
    assert r.status_code == 409, r.text
    assert listar(client, propietario, establecimiento_publicado) == [h]


def disponibilidad(client, est, servicio, fecha, **params):
    return client.get(f'/establecimientos/{est["id_establecimiento"]}/disponibilidad', params=dict(id_servicio=servicio['id_servicio'], fecha=fecha.isoformat()) | params)


@pytest.mark.parametrize('dias', [-4, 40])
def test_disponibilidad_fuera_de_ventana(client, establecimiento_publicado, servicio, fecha_reserva, dias):
    r = disponibilidad(client, establecimiento_publicado, servicio, fecha_reserva + timedelta(days=dias))
    assert r.status_code == 422, r.text


def test_disponibilidad_no_publicado(client, establecimiento, servicio, fecha_reserva):
    r = disponibilidad(client, establecimiento, servicio, fecha_reserva)
    assert r.status_code == 404, r.text


def test_disponibilidad_sin_acompanantes(client, propietario, establecimiento_publicado, servicio, fecha_reserva):
    r = client.patch(f'/establecimientos/{establecimiento_publicado["id_establecimiento"]}/configuracion', headers=propietario['headers'], json=dict(permite_acompanantes=False))
    assert r.status_code == 200, r.text
    r = disponibilidad(client, establecimiento_publicado, servicio, fecha_reserva, cantidad_personas=2)
    assert r.status_code == 422, r.text
    assert disponibilidad(client, establecimiento_publicado, servicio, fecha_reserva).status_code == 200


def test_disponibilidad_automatica_oculta_recursos(client, establecimiento_publicado, servicio, fecha_reserva, escenario_automatico):
    r = disponibilidad(client, establecimiento_publicado, servicio, fecha_reserva)
    assert r.status_code == 200, r.text
    horarios = r.json()['horarios']
    assert horarios and all(h['recursos'] == [] and h['cantidad_recursos_disponibles'] == 3 for h in horarios)
    r = disponibilidad(client, establecimiento_publicado, servicio, fecha_reserva, id_recurso=escenario_automatico['pequena']['id_recurso'])
    assert r.status_code == 422, r.text
