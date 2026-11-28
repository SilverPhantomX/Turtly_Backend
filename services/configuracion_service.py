from services.auditoria_service import (
    registrar_evento, AccionAuditoria, EntidadAuditoria
)

from fastapi import HTTPException
from services.establecimiento_service import bloquear_establecimiento_activo, revisar_publicacion

from sqlalchemy.orm import Session

from models.configuracion_model import ConfiguracionEstablecimiento
from schemas.configuracion_schema import ConfiguracionActualizar


def obtener_configuracion(
    db: Session,
    id_establecimiento: int
):

    return db.get(
        ConfiguracionEstablecimiento,
        id_establecimiento
    )


def actualizar_configuracion(db: Session, configuracion: ConfiguracionEstablecimiento, datos: ConfiguracionActualizar, *, id_operador: int):
    try:
        bloquear_establecimiento_activo(db, configuracion.id_establecimiento)
        db.refresh(configuracion)
        cambios = datos.model_dump(exclude_unset=True)
        hubo_cambios = any(getattr(configuracion, campo) != valor for campo, valor in cambios.items())
        for campo, valor in cambios.items():
            if valor is None and campo not in ("max_reservas_activas", "instrucciones_reserva"):
                raise HTTPException(422, f"{campo} no puede ser nulo")
            setattr(configuracion, campo, valor)
        if configuracion.anticipacion_minima_minutos >= configuracion.anticipacion_maxima_dias * 1440:
            raise HTTPException(422, "La anticipación mínima debe ser inferior a la máxima")
        revisar_publicacion(db, configuracion.id_establecimiento, id_operador=id_operador)
        if hubo_cambios:
            registrar_evento(
                db=db,
                accion=AccionAuditoria.CONFIGURACION_MODIFICADA,
                entidad=EntidadAuditoria.CONFIGURACION,
                id_entidad=configuracion.id_establecimiento,
                id_usuario=id_operador,
                id_establecimiento=configuracion.id_establecimiento,
            )
        db.commit()
        db.refresh(configuracion)
        return configuracion
    except Exception:
        db.rollback()
        raise
