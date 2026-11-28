from datetime import datetime, timedelta, timezone

import pytest

from sqlalchemy import select, func

from models.reserva_model import Reserva
from models.auditoria_model import EventoAuditoria

from services.expiracion_service import (
    reserva_vencida,
    expirar_reservas_establecimiento,
    obtener_establecimientos_con_reservas_vencidas
)


def vencer_reserva(db, reserva):

    registro = db.get(
        Reserva,
        reserva["id_reserva"]
    )

    registro.fecha_expiracion = (
        datetime.now(timezone.utc)
        - timedelta(minutes=1)
    )

    db.commit()

    return registro


def contar_eventos_expiracion(db, id_reserva):

    return db.scalar(
        select(func.count())
        .select_from(EventoAuditoria)
        .where(
            EventoAuditoria.accion == "reserva.expirada",
            EventoAuditoria.id_entidad == str(id_reserva)
        )
    )
    
def test_expirar_reserva_pendiente(db, reserva):

    registro = vencer_reserva(db, reserva)

    cantidad = expirar_reservas_establecimiento(
        db,
        registro.id_establecimiento
    )

    db.commit()

    db.refresh(registro)

    assert cantidad == 1

    assert registro.estado == "Expirada"

    assert registro.fecha_expirada is not None

    assert registro.codigo_acceso is None


def test_no_expirar_reserva_vigente(db, reserva):

    registro = db.get(
        Reserva,
        reserva["id_reserva"]
    )

    cantidad = expirar_reservas_establecimiento(
        db,
        registro.id_establecimiento
    )

    assert cantidad == 0

    assert registro.estado == "Pendiente"


def test_no_expirar_reserva_confirmada(
    db, reserva_confirmada
):

    registro = vencer_reserva(
        db,
        reserva_confirmada
    )

    cantidad = expirar_reservas_establecimiento(
        db,
        registro.id_establecimiento
    )

    assert cantidad == 0

    assert registro.estado == "Confirmada"


def test_expiracion_no_se_duplica(db, reserva):

    registro = vencer_reserva(db, reserva)

    primera = expirar_reservas_establecimiento(
        db,
        registro.id_establecimiento
    )

    db.commit()

    segunda = expirar_reservas_establecimiento(
        db,
        registro.id_establecimiento
    )

    db.commit()

    assert primera == 1

    assert segunda == 0

    assert contar_eventos_expiracion(
        db,
        registro.id_reserva
    ) == 1


def test_expiracion_rollback(db, reserva):

    registro = vencer_reserva(db, reserva)

    id_reserva = registro.id_reserva

    expirar_reservas_establecimiento(
        db,
        registro.id_establecimiento
    )

    db.rollback()

    registro = db.get(Reserva, id_reserva)

    assert registro.estado == "Pendiente"

    assert registro.fecha_expirada is None

    assert contar_eventos_expiracion(
        db, id_reserva
    ) == 0
    
def test_auditoria_expiracion(db, reserva):

    registro = vencer_reserva(db, reserva)

    expirar_reservas_establecimiento(
        db,
        registro.id_establecimiento
    )

    db.commit()

    evento = db.scalar(
        select(EventoAuditoria)
        .where(
            EventoAuditoria.accion == "reserva.expirada",
            EventoAuditoria.id_entidad ==
            str(registro.id_reserva)
        )
    )

    assert evento is not None

    assert evento.id_usuario is None

    assert evento.id_establecimiento == (
        registro.id_establecimiento
    )

    assert evento.detalles["estado_anterior"] == "Pendiente"

    assert evento.detalles["estado_nuevo"] == "Expirada"


def test_detectar_establecimiento_con_vencimientos(
    db, reserva
):

    registro = vencer_reserva(db, reserva)

    establecimientos = (
        obtener_establecimientos_con_reservas_vencidas(
            db
        )
    )

    assert registro.id_establecimiento in establecimientos


def test_detectar_vencimiento_por_hora_inicio(
    db, reserva
):

    registro = db.get(
        Reserva,
        reserva["id_reserva"]
    )

    ahora = datetime.now(timezone.utc)

    registro.fecha_inicio = ahora - timedelta(hours=2)

    registro.fecha_termino = ahora - timedelta(hours=1)

    registro.fecha_expiracion = None

    db.commit()

    assert reserva_vencida(registro, ahora)

    cantidad = expirar_reservas_establecimiento(
        db,
        registro.id_establecimiento
    )

    assert cantidad == 1

    assert registro.estado == "Expirada"
    
def test_no_confirmar_reserva_vencida(
    client, db, propietario, reserva
):

    vencer_reserva(db, reserva)

    id_est = reserva["id_establecimiento"]

    id_res = reserva["id_reserva"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/reservas/admin/{id_res}/estado",
        headers=propietario["headers"],
        json={"estado": "Confirmada"}
    )

    assert respuesta.status_code == 409, respuesta.text

    registro = db.get(
        Reserva,
        id_res,
        populate_existing=True
    )

    assert registro.estado == "Expirada"


def test_cliente_no_cancela_reserva_vencida(
    client, db, cliente, reserva
):

    vencer_reserva(db, reserva)

    id_res = reserva["id_reserva"]

    respuesta = client.patch(
        f"/reservas/mis-reservas/{id_res}/cancelar",
        headers=cliente["headers"],
        json={
            "motivo_cancelacion": "Prueba"
        }
    )

    assert respuesta.status_code == 409, respuesta.text

    registro = db.get(
        Reserva,
        id_res,
        populate_existing=True
    )

    assert registro.estado == "Expirada"


def test_admin_no_cancela_reserva_vencida(
    client, db, propietario, reserva
):

    vencer_reserva(db, reserva)

    id_est = reserva["id_establecimiento"]

    id_res = reserva["id_reserva"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/reservas/admin/{id_res}/cancelar",
        headers=propietario["headers"],
        json={
            "motivo_cancelacion": "Prueba"
        }
    )

    assert respuesta.status_code == 409, respuesta.text

    registro = db.get(
        Reserva,
        id_res,
        populate_existing=True
    )

    assert registro.estado == "Expirada"
    
def test_reserva_expirada_libera_horario(
    client, db, cliente2, reserva
):

    vencer_reserva(db, reserva)

    id_est = reserva["id_establecimiento"]

    respuesta = client.post(
        f"/establecimientos/{id_est}/reservas",
        headers=cliente2["headers"],
        json={
            "id_servicio": reserva["id_servicio"],
            "id_recurso": reserva["id_recurso"],
            "fecha_inicio": reserva["fecha_inicio"],
            "cantidad_personas": 2
        }
    )

    assert respuesta.status_code == 201, respuesta.text

    anterior = db.get(
        Reserva,
        reserva["id_reserva"],
        populate_existing=True
    )

    assert anterior.estado == "Expirada"

    assert respuesta.json()["id_reserva"] != (
        anterior.id_reserva
    )