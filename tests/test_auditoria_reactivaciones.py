import pytest
from sqlalchemy import select, func
from models.auditoria_model import EventoAuditoria


def eventos(db, id_est, accion, identificador):
    return db.scalars(select(EventoAuditoria).where(
        EventoAuditoria.id_establecimiento == id_est,
        EventoAuditoria.accion == accion,
        EventoAuditoria.id_entidad == str(identificador)
    )).all()


@pytest.mark.parametrize("fixture,ruta,campo,accion", [
    ("recurso", "recursos", "id_recurso", "recurso.reactivado"),
    ("servicio", "servicios", "id_servicio", "servicio.reactivado"),
    ("horario", "horarios", "id_horario", "horario.reactivado"),
    ("imagen", "imagenes", "id_imagen", "imagen.reactivada"),
    ("bloqueo", "bloqueos", "id_bloqueo", "bloqueo.reactivado"),
])
def test_auditoria_reactivar_elemento(client, db, propietario, establecimiento,
                                      request, fixture, ruta, campo, accion):
    elemento = request.getfixturevalue(fixture)
    id_est = establecimiento["id_establecimiento"]
    identificador = elemento[campo]
    url = f"/establecimientos/{id_est}/{ruta}/{identificador}"
    headers = propietario["headers"]
    respuesta = client.patch(url + "/desactivar", headers=headers)
    assert respuesta.status_code == 200, respuesta.text
    antes = len(eventos(db, id_est, accion, identificador))
    respuesta = client.patch(url + "/reactivar", headers=headers)
    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["activo"] is True
    registros = eventos(db, id_est, accion, identificador)
    assert len(registros) == antes + 1
    evento = next(e for e in registros if str(e.request_id) == respuesta.headers["X-Request-ID"])
    assert evento.id_usuario == propietario["id_usuario"]
    assert evento.detalles == {"activo_anterior": False, "activo_nuevo": True}
    repetida = client.patch(url + "/reactivar", headers=headers)
    assert repetida.status_code == 200, repetida.text
    assert len(eventos(db, id_est, accion, identificador)) == antes + 1


def test_auditoria_ciclo_establecimiento(client, db, propietario, establecimiento_publicado):
    id_est = establecimiento_publicado["id_establecimiento"]
    url = f"/establecimientos/{id_est}"
    headers = propietario["headers"]
    respuesta = client.patch(url + "/desactivar", headers=headers)
    assert respuesta.status_code == 200, respuesta.text
    for accion in ("establecimiento.desactivado", "establecimiento.despublicado"):
        registros = eventos(db, id_est, accion, id_est)
        evento = next(e for e in registros if str(e.request_id) == respuesta.headers["X-Request-ID"])
        assert evento.id_usuario == propietario["id_usuario"]
    respuesta = client.patch(url + "/reactivar", headers=headers)
    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["publicado"] is False
    registros = eventos(db, id_est, "establecimiento.reactivado", id_est)
    assert len(registros) == 1
    assert registros[0].id_usuario == propietario["id_usuario"]
    assert registros[0].detalles["activo_nuevo"] is True
    assert client.patch(url + "/reactivar", headers=headers).status_code == 200
    assert len(eventos(db, id_est, "establecimiento.reactivado", id_est)) == 1


def test_auditoria_reactivacion_no_autorizada(client, db, propietario, cliente2, establecimiento, recurso):
    id_est = establecimiento["id_establecimiento"]
    id_rec = recurso["id_recurso"]
    url = f"/establecimientos/{id_est}/recursos/{id_rec}"
    assert client.patch(url + "/desactivar", headers=propietario["headers"]).status_code == 200
    antes = len(eventos(db, id_est, "recurso.reactivado", id_rec))
    respuesta = client.patch(url + "/reactivar", headers=cliente2["headers"])
    assert respuesta.status_code == 403, respuesta.text
    assert len(eventos(db, id_est, "recurso.reactivado", id_rec)) == antes
    consulta = client.get(url, headers=propietario["headers"])
    assert consulta.json()["activo"] is False
