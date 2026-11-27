from fastapi import HTTPException
from services.establecimiento_service import bloquear_establecimiento_activo, revisar_publicacion

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from models.recurso_servicio_model import RecursoServicio
from models.reserva_model import Reserva
from models.recurso_model import Recurso
from models.servicio_model import Servicio
from models.establecimiento_model import Establecimiento


def obtener_asociaciones(
    db: Session,
    id_establecimiento: int,
    incluir_inactivas: bool = False
):

    consulta = (
        select(RecursoServicio)
        .options(
            joinedload(RecursoServicio.recurso),
            joinedload(RecursoServicio.servicio)
        )
        .where(
            RecursoServicio.id_establecimiento == id_establecimiento
        )
    )

    if not incluir_inactivas:
        consulta = consulta.where(
            RecursoServicio.activo.is_(True)
        )

    return db.scalars(
        consulta.order_by(
            RecursoServicio.id_recurso,
            RecursoServicio.id_servicio
        )
    ).all()


def obtener_asociacion(
    db: Session,
    id_establecimiento: int,
    id_recurso: int,
    id_servicio: int
):

    consulta = select(RecursoServicio).where(
        RecursoServicio.id_establecimiento == id_establecimiento,
        RecursoServicio.id_recurso == id_recurso,
        RecursoServicio.id_servicio == id_servicio
    )

    return db.scalar(consulta)


def asociar_recurso_servicio(
    db: Session,
    id_establecimiento: int,
    id_recurso: int,
    id_servicio: int
):

    bloquear_establecimiento_activo(db, id_establecimiento)
    recurso = db.get(Recurso, id_recurso, populate_existing=True)
    servicio = db.get(Servicio, id_servicio, populate_existing=True)
    if (recurso is None or servicio is None or recurso.id_establecimiento != id_establecimiento or servicio.id_establecimiento != id_establecimiento or not recurso.activo or not servicio.activo):
        raise HTTPException(409, "Recurso o servicio no disponible para asociar")
    asociacion = obtener_asociacion(
        db,
        id_establecimiento,
        id_recurso,
        id_servicio
    )

    if asociacion is not None:
        db.refresh(asociacion)
        asociacion.activo = True

    else:
        asociacion = RecursoServicio(
            id_establecimiento=id_establecimiento,
            id_recurso=id_recurso,
            id_servicio=id_servicio,
            activo=True
        )

        db.add(asociacion)

    return asociacion


def crear_asociaciones(
    db: Session,
    id_establecimiento: int,
    ids_recursos: list[int],
    ids_servicios: list[int]
):

    asociaciones = []

    try:

        for id_recurso in sorted(set(ids_recursos)):

            for id_servicio in sorted(set(ids_servicios)):

                asociacion = asociar_recurso_servicio(
                    db,
                    id_establecimiento,
                    id_recurso,
                    id_servicio
                )

                asociaciones.append(asociacion)

        db.commit()

    except Exception:
        db.rollback()
        raise

    for asociacion in asociaciones:
        db.refresh(asociacion)

    return asociaciones


def tiene_reservas_activas(
    db: Session,
    asociacion: RecursoServicio
) -> bool:

    consulta = select(Reserva.id_reserva).where(
        Reserva.id_establecimiento == asociacion.id_establecimiento,
        Reserva.id_recurso == asociacion.id_recurso,
        Reserva.id_servicio == asociacion.id_servicio,
        Reserva.estado.in_(["Pendiente", "Confirmada"]),
        Reserva.fecha_termino > datetime.now(timezone.utc)
    ).limit(1)

    return db.scalar(consulta) is not None


def desactivar_asociacion(db: Session, asociacion: RecursoServicio):
    try:
        bloquear_establecimiento_activo(db, asociacion.id_establecimiento)
        db.refresh(asociacion)
        if tiene_reservas_activas(db, asociacion):
            raise HTTPException(409, "La asociación tiene reservas activas")
        asociacion.activo = False
        revisar_publicacion(db, asociacion.id_establecimiento)
        db.commit()
        db.refresh(asociacion)
        return asociacion
    except Exception:
        db.rollback()
        raise
