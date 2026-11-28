from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from models.reserva_model import Reserva
from services.acceso_service import dentro_ventana_ingreso
from services.concurrencia_service import bloquear_establecimiento
from services.membresia_service import obtener_membresia
from services.auditoria_service import registrar_evento, AccionAuditoria, EntidadAuditoria
from schemas.acceso_schema import IngresoRespuesta


def verificar_codigo(db: Session, id_establecimiento: int, id_operador: int, codigo: str) -> IngresoRespuesta:
    try:
        # Misma jerarquia de bloqueos que las operaciones de reservas.
        if not bloquear_establecimiento(db, id_establecimiento):
            raise HTTPException(403, 'No tienes acceso a este establecimiento')
        membresia = obtener_membresia(db, id_operador, id_establecimiento)
        if membresia is None or membresia.rol not in ('propietario', 'administrador', 'trabajador'):
            raise HTTPException(403, 'No tienes permisos para esta operacion')
        reserva = db.scalar(select(Reserva).where(
            Reserva.id_establecimiento == id_establecimiento,
            Reserva.codigo_acceso == codigo.upper(),
        ).with_for_update().execution_options(populate_existing=True))
        if reserva is None:
            raise HTTPException(404, 'Codigo de acceso no valido')
        ahora = datetime.now(timezone.utc)
        if reserva.estado != 'Confirmada':
            raise HTTPException(409, 'La reserva no permite el ingreso')
        if reserva.fecha_ingreso is not None:
            raise HTTPException(409, 'El ingreso ya fue registrado')
        if not dentro_ventana_ingreso(ahora, reserva.fecha_inicio, reserva.fecha_termino):
            raise HTTPException(409, 'Fuera del horario permitido de ingreso')
        reserva.fecha_ingreso = ahora
        reserva.id_usuario_ingreso = id_operador
        registrar_evento(db=db, accion=AccionAuditoria.RESERVA_INGRESO_REGISTRADO,
                         entidad=EntidadAuditoria.RESERVA, id_entidad=reserva.id_reserva,
                         id_usuario=id_operador, id_establecimiento=id_establecimiento,
                         detalles={'id_usuario_afectado': reserva.id_usuario})
        db.flush()
        respuesta = IngresoRespuesta.model_validate(reserva)
        db.commit()
        return respuesta
    except Exception:
        db.rollback()
        raise
