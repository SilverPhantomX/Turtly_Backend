from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.bloqueo_model import BloqueoHorario
from models.reserva_model import Reserva

from schemas.bloqueo_schema import BloqueoCrear


def obtener_bloqueos(
    db: Session,
    id_establecimiento: int,
    incluir_inactivos: bool = False,
    incluir_pasados: bool = False
):

    consulta = select(BloqueoHorario).where(
        BloqueoHorario.id_establecimiento == id_establecimiento
    )

    if not incluir_inactivos:
        consulta = consulta.where(
            BloqueoHorario.activo.is_(True)
        )

    if not incluir_pasados:
        consulta = consulta.where(
            BloqueoHorario.fecha_termino >
            datetime.now(timezone.utc)
        )

    consulta = consulta.order_by(
        BloqueoHorario.fecha_inicio
    )

    return db.scalars(consulta).all()


def obtener_bloqueo(
    db: Session,
    id_establecimiento: int,
    id_bloqueo: int
):

    consulta = select(BloqueoHorario).where(
        BloqueoHorario.id_establecimiento == id_establecimiento,
        BloqueoHorario.id_bloqueo == id_bloqueo
    )

    return db.scalar(consulta)


def obtener_reservas_afectadas(
    db: Session,
    id_establecimiento: int,
    datos: BloqueoCrear
):

    consulta = select(Reserva).where(
        Reserva.id_establecimiento == id_establecimiento,
        Reserva.estado.in_(["Pendiente", "Confirmada"]),
        Reserva.fecha_inicio < datos.fecha_termino,
        Reserva.fecha_termino > datos.fecha_inicio
    )

    if datos.id_recurso is not None:

        consulta = consulta.where(
            Reserva.id_recurso == datos.id_recurso
        )

    return db.scalars(consulta).all()


def crear_bloqueo(
    db: Session,
    id_establecimiento: int,
    id_usuario: int,
    datos: BloqueoCrear
):

    bloqueo = BloqueoHorario(
        id_establecimiento=id_establecimiento,
        id_usuario=id_usuario,
        **datos.model_dump(),
        activo=True
    )

    db.add(bloqueo)
    db.commit()
    db.refresh(bloqueo)

    return bloqueo


def desactivar_bloqueo(
    db: Session,
    bloqueo: BloqueoHorario
):

    bloqueo.activo = False

    db.commit()
    db.refresh(bloqueo)

    return bloqueo