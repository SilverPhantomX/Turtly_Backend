from fastapi import HTTPException
from services.establecimiento_service import bloquear_establecimiento_activo, revisar_publicacion

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.servicio_model import Servicio
from models.reserva_model import Reserva
from models.establecimiento_model import Establecimiento

from schemas.servicio_schema import (
    ServicioCrear,
    ServicioActualizar
)


def obtener_servicios(
    db: Session,
    id_establecimiento: int,
    incluir_inactivos: bool = False
):

    consulta = select(Servicio).where(
        Servicio.id_establecimiento == id_establecimiento
    )

    if not incluir_inactivos:
        consulta = consulta.where(
            Servicio.activo.is_(True)
        )

    consulta = consulta.order_by(Servicio.id_servicio)

    return db.scalars(consulta).all()


def obtener_servicio(
    db: Session,
    id_establecimiento: int,
    id_servicio: int
):

    consulta = select(Servicio).where(
        Servicio.id_establecimiento == id_establecimiento,
        Servicio.id_servicio == id_servicio
    )

    return db.scalar(consulta)


def crear_servicio(
    db: Session,
    id_establecimiento: int,
    datos: ServicioCrear
):

    bloquear_establecimiento_activo(db, id_establecimiento)
    servicio = Servicio(
        id_establecimiento=id_establecimiento,
        **datos.model_dump()
    )

    db.add(servicio)
    db.commit()
    db.refresh(servicio)

    return servicio


def actualizar_servicio(db: Session, servicio: Servicio, datos: ServicioActualizar):
    try:
        bloquear_establecimiento_activo(db, servicio.id_establecimiento)
        db.refresh(servicio)
        if not servicio.activo:
            raise HTTPException(409, "El servicio está inactivo")
        cambios = datos.model_dump(exclude_unset=True)
        if "duracion_minutos" in cambios and cambios["duracion_minutos"] != servicio.duracion_minutos and tiene_reservas_activas(db, servicio.id_servicio):
            raise HTTPException(409, "No se puede cambiar la duración con reservas activas")
        for campo, valor in cambios.items():
            setattr(servicio, campo, valor)
        revisar_publicacion(db, servicio.id_establecimiento)
        db.commit()
        db.refresh(servicio)
        return servicio
    except Exception:
        db.rollback()
        raise


def tiene_reservas_activas(
    db: Session,
    id_servicio: int
) -> bool:

    consulta = select(Reserva.id_reserva).where(
        Reserva.id_servicio == id_servicio,
        Reserva.estado.in_(["Pendiente", "Confirmada"]),
        Reserva.fecha_termino > datetime.now(timezone.utc)
    ).limit(1)

    return db.scalar(consulta) is not None


def desactivar_servicio(db: Session, servicio: Servicio):
    try:
        bloquear_establecimiento_activo(db, servicio.id_establecimiento)
        db.refresh(servicio)
        if tiene_reservas_activas(db, servicio.id_servicio):
            raise HTTPException(409, "El servicio tiene reservas activas")
        servicio.activo = False
        revisar_publicacion(db, servicio.id_establecimiento)
        db.commit()
        db.refresh(servicio)
        return servicio
    except Exception:
        db.rollback()
        raise
