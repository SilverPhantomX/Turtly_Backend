from uuid import UUID

import pytest

from sqlalchemy import select, func

from models.auditoria_model import EventoAuditoria


def obtener_evento(
    db,
    accion,
    id_entidad
):

    return db.scalar(
        select(EventoAuditoria)
        .where(
            EventoAuditoria.accion == accion,
            EventoAuditoria.id_entidad == str(id_entidad)
        )
        .order_by(
            EventoAuditoria.fecha_evento.desc()
        )
        .limit(1)
    )


def contar_eventos(db):

    return db.scalar(
        select(func.count())
        .select_from(EventoAuditoria)
    )


def test_auditoria_creacion_reserva(
    db, reserva, cliente
):

    evento = obtener_evento(
        db,
        "reserva.creada",
        reserva["id_reserva"]
    )

    assert evento is not None

    assert evento.id_usuario == cliente["id_usuario"]

    assert evento.detalles["estado_nuevo"] == "Pendiente"


def test_auditoria_reserva_request_id(
    db, reserva
):

    evento = obtener_evento(
        db,
        "reserva.creada",
        reserva["id_reserva"]
    )

    assert evento is not None

    assert isinstance(evento.request_id, UUID)


def test_auditoria_confirmacion(
    client, db, propietario, reserva
):

    id_est = reserva["id_establecimiento"]
    id_res = reserva["id_reserva"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/reservas/admin/{id_res}/estado",
        headers=propietario["headers"],
        json={"estado": "Confirmada"}
    )

    assert respuesta.status_code == 200, respuesta.text

    evento = obtener_evento(
        db, "reserva.confirmada", id_res
    )

    assert evento is not None

    assert evento.id_usuario == propietario["id_usuario"]

    assert evento.detalles["estado_anterior"] == "Pendiente"

    assert evento.detalles["estado_nuevo"] == "Confirmada"

    assert str(evento.request_id) == (
        respuesta.headers["X-Request-ID"]
    )


def test_auditoria_cancelacion_cliente(
    client, db, cliente, reserva
):

    id_res = reserva["id_reserva"]

    respuesta = client.patch(
        f"/reservas/mis-reservas/{id_res}/cancelar",
        headers=cliente["headers"],
        json={
            "motivo_cancelacion": "Motivo de prueba"
        }
    )

    assert respuesta.status_code == 200, respuesta.text

    evento = obtener_evento(
        db, "reserva.cancelada", id_res
    )

    assert evento is not None

    assert evento.id_usuario == cliente["id_usuario"]

    assert evento.detalles["estado_nuevo"] == "Cancelada"


def test_auditoria_cancelacion_admin(
    client, db, propietario, reserva
):

    id_est = reserva["id_establecimiento"]
    id_res = reserva["id_reserva"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/reservas/admin/{id_res}/cancelar",
        headers=propietario["headers"],
        json={
            "motivo_cancelacion": "Motivo de prueba"
        }
    )

    assert respuesta.status_code == 200, respuesta.text

    evento = obtener_evento(
        db, "reserva.cancelada", id_res
    )

    assert evento is not None

    assert evento.id_usuario == propietario["id_usuario"]

    assert evento.detalles["id_usuario_afectado"] == (
        reserva["id_usuario"]
    )


def test_auditoria_rechazo_reserva(
    client, db, propietario, reserva
):

    id_est = reserva["id_establecimiento"]
    id_res = reserva["id_reserva"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/reservas/admin/{id_res}/estado",
        headers=propietario["headers"],
        json={"estado": "Rechazada"}
    )

    assert respuesta.status_code == 200, respuesta.text

    evento = obtener_evento(
        db, "reserva.rechazada", id_res
    )

    assert evento is not None

    assert evento.detalles["estado_nuevo"] == "Rechazada"


def test_operacion_fallida_no_registra_evento(
    client, db, cliente2, reserva
):

    cantidad_anterior = contar_eventos(db)

    respuesta = client.patch(
        f"/reservas/mis-reservas/{reserva['id_reserva']}/cancelar",
        headers=cliente2["headers"],
        json={
            "motivo_cancelacion": "Sin autorizacion"
        }
    )

    assert respuesta.status_code == 404

    assert contar_eventos(db) == cantidad_anterior


def test_auditoria_personal_agregado(
    db, propietario, personal
):

    id_mem = personal["trabajador"]["id_membresia"]

    evento = obtener_evento(
        db, "personal.agregado", id_mem
    )

    assert evento is not None

    assert evento.id_usuario == propietario["id_usuario"]

    assert evento.detalles["rol_nuevo"] == "trabajador"


def test_auditoria_cambio_rol(
    client, db, propietario, establecimiento, personal
):

    id_est = establecimiento["id_establecimiento"]
    id_mem = personal["trabajador"]["id_membresia"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/personal/{id_mem}/rol",
        headers=propietario["headers"],
        json={"rol": "administrador"}
    )

    assert respuesta.status_code == 200, respuesta.text

    evento = obtener_evento(
        db, "personal.rol_modificado", id_mem
    )

    assert evento is not None

    assert evento.detalles == {
        "id_usuario_afectado": (
            personal["trabajador"]["id_usuario"]
        ),
        "rol_anterior": "trabajador",
        "rol_nuevo": "administrador"
    }


@pytest.mark.parametrize(
    "accion, evento_esperado",
    [
        ("desactivar", "personal.desactivado"),
        ("reactivar", "personal.reactivado")
    ]
)
def test_auditoria_estado_personal(
    client,
    db,
    propietario,
    establecimiento,
    personal,
    accion,
    evento_esperado
):

    id_est = establecimiento["id_establecimiento"]
    id_mem = personal["trabajador"]["id_membresia"]

    ruta = f"/establecimientos/{id_est}/personal/{id_mem}"

    if accion == "reactivar":

        previa = client.patch(
            f"{ruta}/desactivar",
            headers=propietario["headers"]
        )

        assert previa.status_code == 200

    respuesta = client.patch(
        f"{ruta}/{accion}",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    evento = obtener_evento(
        db, evento_esperado, id_mem
    )

    assert evento is not None

    assert evento.id_usuario == propietario["id_usuario"]

    assert evento.detalles["activo_nuevo"] == (
        accion == "reactivar"
    )


def test_auditoria_no_expone_secretos(
    db, reserva_confirmada
):

    evento = obtener_evento(
        db,
        "reserva.creada",
        reserva_confirmada["id_reserva"]
    )

    assert evento is not None

    campos_prohibidos = {
        "codigo_acceso",
        "contrasena",
        "contrasena_hash",
        "access_token",
        "refresh_token",
        "token_hash"
    }

    assert not campos_prohibidos.intersection(
        evento.detalles.keys()
    )