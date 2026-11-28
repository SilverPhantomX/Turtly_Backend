import pytest
from sqlalchemy import select, func
from fastapi import HTTPException
from models.auditoria_model import EventoAuditoria
from models.recurso_model import Recurso
import services.recurso_service as recurso_service


def eventos(db, accion, id_entidad):
    return db.scalars(select(EventoAuditoria).where(
        EventoAuditoria.accion == accion,
        EventoAuditoria.id_entidad == str(id_entidad)
    )).all()


def comprobar(db, accion, id_entidad, propietario, establecimiento, respuesta=None):
    registros = eventos(db, accion, id_entidad)
    assert len(registros) == 1
    evento = registros[0]
    assert evento.id_usuario == propietario['id_usuario']
    assert evento.id_establecimiento == establecimiento['id_establecimiento']
    assert evento.request_id is not None
    if respuesta is not None:
        assert str(evento.request_id) == respuesta.headers['X-Request-ID']
    return evento


def test_auditoria_crear_establecimiento(db, propietario, establecimiento):
    comprobar(db, 'establecimiento.creado', establecimiento['id_establecimiento'], propietario, establecimiento)


def test_auditoria_crear_recurso(db, propietario, establecimiento, recurso):
    comprobar(db, 'recurso.creado', recurso['id_recurso'], propietario, establecimiento)


def test_auditoria_crear_servicio(db, propietario, establecimiento, servicio):
    comprobar(db, 'servicio.creado', servicio['id_servicio'], propietario, establecimiento)


@pytest.mark.parametrize('tipo,accion,datos', [
    ('recurso', 'modificado', {'nombre': 'Sala modificada'}),
    ('servicio', 'modificado', {'nombre': 'Servicio modificado'}),
    ('recurso', 'desactivado', None),
    ('servicio', 'desactivado', None),
])
def test_auditoria_mutaciones(client, db, propietario, establecimiento, recurso, servicio, tipo, accion, datos):
    objeto = recurso if tipo == 'recurso' else servicio
    identificador = objeto['id_' + tipo]
    ruta = f"/establecimientos/{establecimiento['id_establecimiento']}/{tipo}s/{identificador}"
    if accion == 'desactivado':
        ruta += '/desactivar'
    r = client.patch(ruta, headers=propietario['headers'], json=datos)
    assert r.status_code == 200, r.text
    evento = comprobar(db, f'{tipo}.{accion}', identificador, propietario, establecimiento, r)
    if accion == 'desactivado':
        assert evento.detalles == {'activo_anterior': True, 'activo_nuevo': False}


def test_auditoria_editar_establecimiento(client, db, propietario, establecimiento):
    id_est = establecimiento['id_establecimiento']
    r = client.patch(f'/establecimientos/{id_est}', headers=propietario['headers'], json={'nombre': 'Nombre actualizado'})
    assert r.status_code == 200, r.text
    comprobar(db, 'establecimiento.modificado', id_est, propietario, establecimiento, r)


def test_auditoria_configuracion(client, db, propietario, establecimiento):
    id_est = establecimiento['id_establecimiento']
    r = client.patch(f'/establecimientos/{id_est}/configuracion', headers=propietario['headers'], json={'confirmacion_automatica': True})
    assert r.status_code == 200, r.text
    comprobar(db, 'configuracion.modificada', id_est, propietario, establecimiento, r)


def test_auditoria_publicacion(db, propietario, establecimiento_publicado):
    comprobar(db, 'establecimiento.publicado', establecimiento_publicado['id_establecimiento'], propietario, establecimiento_publicado)


def test_auditoria_despublicacion(client, db, propietario, establecimiento_publicado):
    id_est = establecimiento_publicado['id_establecimiento']
    r = client.patch(f'/establecimientos/{id_est}/despublicar', headers=propietario['headers'])
    assert r.status_code == 200, r.text
    comprobar(db, 'establecimiento.despublicado', id_est, propietario, establecimiento_publicado, r)


def test_auditoria_despublicacion_automatica(client, db, propietario, establecimiento_publicado, servicio):
    id_est = establecimiento_publicado['id_establecimiento']
    r = client.patch(f"/establecimientos/{id_est}/servicios/{servicio['id_servicio']}/desactivar", headers=propietario['headers'])
    assert r.status_code == 200, r.text
    comprobar(db, 'establecimiento.despublicado', id_est, propietario, establecimiento_publicado, r)


def test_auditoria_no_registra_cambio_identico(client, db, propietario, establecimiento, recurso):
    id_rec = recurso['id_recurso']
    r = client.patch(f"/establecimientos/{establecimiento['id_establecimiento']}/recursos/{id_rec}", headers=propietario['headers'], json={'nombre': recurso['nombre']})
    assert r.status_code == 200, r.text
    assert not eventos(db, 'recurso.modificado', id_rec)


def test_auditoria_no_registra_operacion_ajena(client, db, cliente, establecimiento, recurso):
    id_rec = recurso['id_recurso']
    r = client.patch(f"/establecimientos/{establecimiento['id_establecimiento']}/recursos/{id_rec}", headers=cliente['headers'], json={'nombre': 'No autorizado'})
    assert r.status_code == 403, r.text
    assert not eventos(db, 'recurso.modificado', id_rec)


def test_auditoria_rollback_con_operacion(client, db, propietario, establecimiento, recurso, monkeypatch):
    original = recurso_service.registrar_evento
    def fallar(*args, **kwargs):
        original(*args, **kwargs)
        raise HTTPException(409, 'Fallo simulado de auditoria')
    monkeypatch.setattr(recurso_service, 'registrar_evento', fallar)
    id_rec = recurso['id_recurso']
    r = client.patch(f"/establecimientos/{establecimiento['id_establecimiento']}/recursos/{id_rec}", headers=propietario['headers'], json={'nombre': 'Debe revertirse'})
    assert r.status_code == 409, r.text
    assert db.get(Recurso, id_rec, populate_existing=True).nombre == recurso['nombre']
    assert not eventos(db, 'recurso.modificado', id_rec)


def test_auditoria_creacion_masiva(client, db, propietario, establecimiento):
    id_est = establecimiento['id_establecimiento']
    r = client.post(f'/establecimientos/{id_est}/recursos/masivo', headers=propietario['headers'], json={'prefijo': 'Sala masiva', 'numero_inicial': 1, 'cantidad': 2, 'tipo': 'Sala', 'capacidad': 4})
    assert r.status_code == 201, r.text
    assert len(r.json()) == 2
    for recurso in r.json():
        comprobar(db, 'recurso.creado', recurso['id_recurso'], propietario, establecimiento, r)
