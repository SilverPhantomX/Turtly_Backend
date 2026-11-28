from services.auditoria_service import (
    registrar_evento, AccionAuditoria, EntidadAuditoria
)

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
    datos: ServicioCrear,
    *,
    id_operador: int
):

    bloquear_establecimiento_activo(db, id_establecimiento)
    servicio = Servicio(
        id_establecimiento=id_establecimiento,
        **datos.model_dump()
    )

    db.add(servicio)
    db.flush()
    registrar_evento(
        db=db,
        accion=AccionAuditoria.SERVICIO_CREADO,
        entidad=EntidadAuditoria.SERVICIO,
        id_entidad=servicio.id_servicio,
        id_usuario=id_operador,
        id_establecimiento=servicio.id_establecimiento,
    )
    db.commit()
    db.refresh(servicio)

    return servicio


def actualizar_servicio(db: Session, servicio: Servicio, datos: ServicioActualizar, *, id_operador: int):
    try:
        bloquear_establecimiento_activo(db, servicio.id_establecimiento)
        db.refresh(servicio)
        if not servicio.activo:
            raise HTTPException(409, "El servicio está inactivo")
        cambios = datos.model_dump(exclude_unset=True)
        if "duracion_minutos" in cambios and cambios["duracion_minutos"] != servicio.duracion_minutos and tiene_reservas_activas(db, servicio.id_servicio):
            raise HTTPException(409, "No se puede cambiar la duración con reservas activas")
        hubo_cambios = any(getattr(servicio, campo) != valor for campo, valor in cambios.items())
        for campo, valor in cambios.items():
            setattr(servicio, campo, valor)
        revisar_publicacion(db, servicio.id_establecimiento, id_operador=id_operador)
        if hubo_cambios:
            registrar_evento(
                db=db,
                accion=AccionAuditoria.SERVICIO_MODIFICADO,
                entidad=EntidadAuditoria.SERVICIO,
                id_entidad=servicio.id_servicio,
                id_usuario=id_operador,
                id_establecimiento=servicio.id_establecimiento,
            )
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


def desactivar_servicio(db: Session, servicio: Servicio, *, id_operador: int):
    try:
        bloquear_establecimiento_activo(db, servicio.id_establecimiento)
        db.refresh(servicio)
        if tiene_reservas_activas(db, servicio.id_servicio):
            raise HTTPException(409, "El servicio tiene reservas activas")
        activo_anterior = servicio.activo
        servicio.activo = False
        revisar_publicacion(db, servicio.id_establecimiento, id_operador=id_operador)
        if activo_anterior:
            registrar_evento(
                db=db,
                accion=AccionAuditoria.SERVICIO_DESACTIVADO,
                entidad=EntidadAuditoria.SERVICIO,
                id_entidad=servicio.id_servicio,
                id_usuario=id_operador,
                id_establecimiento=servicio.id_establecimiento,
                detalles={"activo_anterior": True, "activo_nuevo": False},
            )
        db.commit()
        db.refresh(servicio)
        return servicio
    except Exception:
        db.rollback()
        raise
