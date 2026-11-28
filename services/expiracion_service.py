from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.reserva_model import Reserva

from services.concurrencia_service import (
    bloquear_establecimiento
)

from services.auditoria_service import (
    registrar_evento,
    AccionAuditoria,
    EntidadAuditoria
)


def calcular_fecha_expiracion(
    ahora: datetime,
    fecha_inicio: datetime,
    tiempo_confirmacion_minutos: int
) -> datetime:

    limite_confirmacion = ahora + timedelta(
        minutes=tiempo_confirmacion_minutos
    )

    return min(
        limite_confirmacion,
        fecha_inicio
    )


def reserva_vencida(
    reserva: Reserva,
    ahora: datetime
) -> bool:

    if reserva.estado != "Pendiente":

        return False

    if reserva.fecha_inicio <= ahora:

        return True

    return (
        reserva.fecha_expiracion is not None
        and reserva.fecha_expiracion <= ahora
    )


def aplicar_expiracion(
    db: Session,
    reserva: Reserva,
    ahora: datetime
) -> bool:

    if not reserva_vencida(reserva, ahora):

        return False

    reserva.estado = "Expirada"

    reserva.fecha_expirada = ahora

    reserva.codigo_acceso = None

    registrar_evento(
        db=db,
        accion=AccionAuditoria.RESERVA_EXPIRADA,
        entidad=EntidadAuditoria.RESERVA,
        id_entidad=reserva.id_reserva,
        id_usuario=None,
        id_establecimiento=reserva.id_establecimiento,
        detalles={
            "estado_anterior": "Pendiente",
            "estado_nuevo": "Expirada",
            "id_usuario_afectado": reserva.id_usuario
        }
    )

    return True


def expirar_reservas_establecimiento(
    db: Session,
    id_establecimiento: int
) -> int:

    if not bloquear_establecimiento(
        db,
        id_establecimiento
    ):

        return 0

    ahora = datetime.now(timezone.utc)

    consulta = (
        select(Reserva)
        .where(
            Reserva.id_establecimiento ==
            id_establecimiento,

            Reserva.estado == "Pendiente",

            (
                (Reserva.fecha_expiracion <= ahora)
                | (Reserva.fecha_inicio <= ahora)
            )
        )
        .order_by(Reserva.id_reserva)
        .execution_options(populate_existing=True)
        .with_for_update()
    )

    reservas = db.scalars(consulta).all()

    cantidad = 0

    for reserva in reservas:

        if aplicar_expiracion(db, reserva, ahora):

            cantidad += 1

    db.flush()

    return cantidad


def obtener_establecimientos_con_reservas_vencidas(
    db: Session,
    limite: int = 100
) -> list[int]:

    ahora = datetime.now(timezone.utc)

    consulta = (
        select(Reserva.id_establecimiento)
        .where(
            Reserva.estado == "Pendiente",

            (
                (Reserva.fecha_expiracion <= ahora)
                | (Reserva.fecha_inicio <= ahora)
            )
        )
        .distinct()
        .order_by(Reserva.id_establecimiento)
        .limit(limite)
    )

    return list(db.scalars(consulta).all())