from services.auditoria_service import (
    registrar_evento, AccionAuditoria, EntidadAuditoria
)

from fastapi import HTTPException
from services.establecimiento_service import bloquear_establecimiento_activo, revisar_publicacion

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.recurso_model import Recurso
from models.reserva_model import Reserva
from models.establecimiento_model import Establecimiento

from schemas.recurso_schema import (
    RecursoCrear,
    RecursoCreacionMasiva,
    RecursoActualizar
)


def obtener_recursos(
    db: Session,
    id_establecimiento: int,
    incluir_inactivos: bool = False
):

    consulta = select(Recurso).where(
        Recurso.id_establecimiento == id_establecimiento
    )

    if not incluir_inactivos:
        consulta = consulta.where(
            Recurso.activo.is_(True)
        )

    consulta = consulta.order_by(Recurso.id_recurso)

    return db.scalars(consulta).all()


def obtener_recurso(
    db: Session,
    id_establecimiento: int,
    id_recurso: int
):

    consulta = select(Recurso).where(
        Recurso.id_establecimiento == id_establecimiento,
        Recurso.id_recurso == id_recurso
    )

    return db.scalar(consulta)


def crear_recurso(
    db: Session,
    id_establecimiento: int,
    datos: RecursoCrear,
    *,
    id_operador: int
):

    bloquear_establecimiento_activo(db, id_establecimiento)
    recurso = Recurso(
        id_establecimiento=id_establecimiento,
        **datos.model_dump()
    )

    db.add(recurso)
    db.flush()
    registrar_evento(
        db=db,
        accion=AccionAuditoria.RECURSO_CREADO,
        entidad=EntidadAuditoria.RECURSO,
        id_entidad=recurso.id_recurso,
        id_usuario=id_operador,
        id_establecimiento=recurso.id_establecimiento,
    )
    db.commit()
    db.refresh(recurso)

    return recurso


def crear_recursos_masivos(
    db: Session,
    id_establecimiento: int,
    datos: RecursoCreacionMasiva,
    *,
    id_operador: int
):

    bloquear_establecimiento_activo(db, id_establecimiento)
    recursos = []

    for numero in range(
        datos.numero_inicial,
        datos.numero_inicial + datos.cantidad
    ):

        recurso = Recurso(
            id_establecimiento=id_establecimiento,
            nombre=f"{datos.prefijo} {numero}",
            tipo=datos.tipo,
            capacidad=datos.capacidad,
            descripcion=datos.descripcion
        )

        recursos.append(recurso)

    db.add_all(recursos)
    db.flush()
    for recurso in recursos:
        registrar_evento(
            db=db,
            accion=AccionAuditoria.RECURSO_CREADO,
            entidad=EntidadAuditoria.RECURSO,
            id_entidad=recurso.id_recurso,
            id_usuario=id_operador,
            id_establecimiento=recurso.id_establecimiento,
        )
    db.commit()

    for recurso in recursos:
        db.refresh(recurso)

    return recursos


def actualizar_recurso(db: Session, recurso: Recurso, datos: RecursoActualizar, *, id_operador: int):
    try:
        bloquear_establecimiento_activo(db, recurso.id_establecimiento)
        db.refresh(recurso)
        if not recurso.activo:
            raise HTTPException(409, "El recurso está inactivo")
        cambios = datos.model_dump(exclude_unset=True)
        if "capacidad" in cambios and cambios["capacidad"] < recurso.capacidad and tiene_reservas_activas(db, recurso.id_recurso):
            raise HTTPException(409, "No se puede reducir la capacidad con reservas activas")
        hubo_cambios = any(getattr(recurso, campo) != valor for campo, valor in cambios.items())
        for campo, valor in cambios.items():
            setattr(recurso, campo, valor)
        revisar_publicacion(db, recurso.id_establecimiento, id_operador=id_operador)
        if hubo_cambios:
            registrar_evento(
                db=db,
                accion=AccionAuditoria.RECURSO_MODIFICADO,
                entidad=EntidadAuditoria.RECURSO,
                id_entidad=recurso.id_recurso,
                id_usuario=id_operador,
                id_establecimiento=recurso.id_establecimiento,
            )
        db.commit()
        db.refresh(recurso)
        return recurso
    except Exception:
        db.rollback()
        raise


def tiene_reservas_activas(
    db: Session,
    id_recurso: int
) -> bool:

    consulta = select(Reserva.id_reserva).where(
        Reserva.id_recurso == id_recurso,
        Reserva.estado.in_(["Pendiente", "Confirmada"]),
        Reserva.fecha_termino > datetime.now(timezone.utc)
    ).limit(1)

    return db.scalar(consulta) is not None


def desactivar_recurso(db: Session, recurso: Recurso, *, id_operador: int):
    try:
        bloquear_establecimiento_activo(db, recurso.id_establecimiento)
        db.refresh(recurso)
        if tiene_reservas_activas(db, recurso.id_recurso):
            raise HTTPException(409, "El recurso tiene reservas activas")
        activo_anterior = recurso.activo
        recurso.activo = False
        revisar_publicacion(db, recurso.id_establecimiento, id_operador=id_operador)
        if activo_anterior:
            registrar_evento(
                db=db,
                accion=AccionAuditoria.RECURSO_DESACTIVADO,
                entidad=EntidadAuditoria.RECURSO,
                id_entidad=recurso.id_recurso,
                id_usuario=id_operador,
                id_establecimiento=recurso.id_establecimiento,
                detalles={"activo_anterior": True, "activo_nuevo": False},
            )
        db.commit()
        db.refresh(recurso)
        return recurso
    except Exception:
        db.rollback()
        raise
