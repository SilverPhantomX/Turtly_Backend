from datetime import datetime, timezone

from services.auditoria_service import (
    registrar_evento, AccionAuditoria, EntidadAuditoria
)

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from models.establecimiento_model import Establecimiento
from models.membresia_model import Membresia
from models.recurso_model import Recurso
from models.servicio_model import Servicio
from models.reserva_model import Reserva
from models.usuario_model import Usuario

from services.concurrencia_service import (
    bloquear_establecimiento
)

from sqlalchemy import or_

from models.horario_model import HorarioRecurso
from models.imagen_model import ImagenEstablecimiento
from models.bloqueo_model import BloqueoHorario

from services.establecimiento_service import (
    revisar_publicacion as revisar_publicacion_central
)


def validar_operador(
    db: Session,
    id_establecimiento: int,
    id_usuario: int,
    roles: list[str]
):

    if not bloquear_establecimiento(
        db,
        id_establecimiento
    ):
        raise HTTPException(
            status_code=404,
            detail="Establecimiento no encontrado"
        )

    consulta = (
        select(Membresia)
        .join(
            Usuario,
            Usuario.id_usuario == Membresia.id_usuario
        )
        .where(
            Membresia.id_establecimiento == id_establecimiento,
            Membresia.id_usuario == id_usuario,
            Membresia.activo.is_(True),
            Usuario.activo.is_(True),
            Membresia.rol.in_(roles)
        )
        .execution_options(populate_existing=True)
    )

    membresia = db.scalar(consulta)

    if membresia is None:
        raise HTTPException(
            status_code=403,
            detail="No tienes permisos para esta operación"
        )

    return membresia


def tiene_reservas_activas(
    db: Session,
    id_establecimiento: int
):

    consulta = select(Reserva.id_reserva).where(
        Reserva.id_establecimiento == id_establecimiento,
        Reserva.estado.in_(["Pendiente", "Confirmada"]),
        Reserva.fecha_termino > datetime.now(timezone.utc)
    ).limit(1)

    return db.scalar(consulta) is not None


def cambiar_estado_establecimiento(
    db: Session,
    id_establecimiento: int,
    id_usuario: int,
    activo: bool
):

    try:

        validar_operador(
            db,
            id_establecimiento,
            id_usuario,
            ["propietario"]
        )

        establecimiento = db.scalar(
            select(Establecimiento)
            .where(
                Establecimiento.id_establecimiento ==
                id_establecimiento
            )
            .execution_options(populate_existing=True)
        )

        if establecimiento.activo == activo:
            db.commit()
            db.refresh(establecimiento)
            return establecimiento

        if not activo:

            if tiene_reservas_activas(
                db,
                id_establecimiento
            ):
                raise HTTPException(
                    status_code=409,
                    detail="El establecimiento tiene reservas activas"
                )

        publicado_anterior = establecimiento.publicado
        establecimiento.activo = activo
        establecimiento.publicado = False

        registrar_evento(
            db=db,
            accion=(AccionAuditoria.ESTABLECIMIENTO_REACTIVADO
                    if activo else AccionAuditoria.ESTABLECIMIENTO_DESACTIVADO),
            entidad=EntidadAuditoria.ESTABLECIMIENTO,
            id_entidad=id_establecimiento,
            id_usuario=id_usuario,
            id_establecimiento=id_establecimiento,
            detalles={"activo_anterior": not activo, "activo_nuevo": activo,
                      "publicado_anterior": publicado_anterior, "publicado_nuevo": False}
        )
        if publicado_anterior:
            registrar_evento(
                db=db, accion=AccionAuditoria.ESTABLECIMIENTO_DESPUBLICADO,
                entidad=EntidadAuditoria.ESTABLECIMIENTO,
                id_entidad=id_establecimiento, id_usuario=id_usuario,
                id_establecimiento=id_establecimiento,
                detalles={"publicado_anterior": True, "publicado_nuevo": False}
            )

        db.commit()
        db.refresh(establecimiento)

        return establecimiento

    except Exception:

        db.rollback()
        raise


def reactivar_elemento(
    db: Session,
    id_establecimiento: int,
    id_usuario: int,
    modelo,
    columna_id,
    identificador: int
):

    try:

        validar_operador(
            db,
            id_establecimiento,
            id_usuario,
            ["propietario", "administrador"]
        )

        establecimiento = db.scalar(
            select(Establecimiento)
            .where(
                Establecimiento.id_establecimiento ==
                id_establecimiento
            )
            .execution_options(populate_existing=True)
        )

        if not establecimiento.activo:
            raise HTTPException(
                status_code=409,
                detail="Primero debes reactivar el establecimiento"
            )

        elemento = db.scalar(
            select(modelo)
            .where(
                modelo.id_establecimiento == id_establecimiento,
                columna_id == identificador
            )
            .execution_options(populate_existing=True)
        )

        if elemento is None:
            raise HTTPException(
                status_code=404,
                detail="Elemento no encontrado"
            )

        if not elemento.activo:
            elemento.activo = True
            accion, entidad = {
                Recurso: (AccionAuditoria.RECURSO_REACTIVADO, EntidadAuditoria.RECURSO),
                Servicio: (AccionAuditoria.SERVICIO_REACTIVADO, EntidadAuditoria.SERVICIO),
            }[modelo]
            registrar_evento(
                db=db, accion=accion, entidad=entidad,
                id_entidad=identificador, id_usuario=id_usuario,
                id_establecimiento=id_establecimiento,
                detalles={"activo_anterior": False, "activo_nuevo": True}
            )

        db.commit()
        db.refresh(elemento)

        return elemento

    except Exception:

        db.rollback()
        raise


def reactivar_recurso(
    db: Session,
    id_establecimiento: int,
    id_usuario: int,
    id_recurso: int
):

    return reactivar_elemento(
        db,
        id_establecimiento,
        id_usuario,
        Recurso,
        Recurso.id_recurso,
        id_recurso
    )


def reactivar_servicio(
    db: Session,
    id_establecimiento: int,
    id_usuario: int,
    id_servicio: int
):

    return reactivar_elemento(
        db,
        id_establecimiento,
        id_usuario,
        Servicio,
        Servicio.id_servicio,
        id_servicio
    )
    
def reactivar_horario(
    db: Session,
    id_establecimiento: int,
    id_usuario: int,
    id_horario: int
):

    try:

        validar_operador(
            db,
            id_establecimiento,
            id_usuario,
            ["propietario", "administrador"]
        )

        validar_establecimiento_activo(
            db,
            id_establecimiento
        )

        horario = db.scalar(
            select(HorarioRecurso)
            .join(
                Recurso,
                Recurso.id_recurso ==
                HorarioRecurso.id_recurso
            )
            .where(
                HorarioRecurso.id_horario == id_horario,
                Recurso.id_establecimiento ==
                id_establecimiento
            )
            .execution_options(populate_existing=True)
        )

        if horario is None:
            raise HTTPException(
                status_code=404,
                detail="Horario no encontrado"
            )

        recurso = db.get(
            Recurso,
            horario.id_recurso
        )

        if not recurso.activo:
            raise HTTPException(
                status_code=409,
                detail="El recurso está inactivo"
            )

        conflicto = db.scalar(
            select(HorarioRecurso.id_horario)
            .where(
                HorarioRecurso.id_recurso ==
                horario.id_recurso,

                HorarioRecurso.dia_semana ==
                horario.dia_semana,

                HorarioRecurso.id_horario !=
                id_horario,

                HorarioRecurso.activo.is_(True),

                HorarioRecurso.hora_apertura <
                horario.hora_cierre,

                HorarioRecurso.hora_cierre >
                horario.hora_apertura
            )
            .limit(1)
        )

        if conflicto is not None:
            raise HTTPException(
                status_code=409,
                detail="El horario se superpone con otro horario activo"
            )

        if not horario.activo:
            horario.activo = True
            registrar_evento(
                db=db, accion=AccionAuditoria.HORARIO_REACTIVADO,
                entidad=EntidadAuditoria.HORARIO, id_entidad=id_horario,
                id_usuario=id_usuario, id_establecimiento=id_establecimiento,
                detalles={"activo_anterior": False, "activo_nuevo": True}
            )

        db.commit()
        db.refresh(horario)

        return horario

    except Exception:

        db.rollback()
        raise
    
def validar_establecimiento_activo(
    db: Session,
    id_establecimiento: int
):

    establecimiento = db.scalar(
        select(Establecimiento)
        .where(
            Establecimiento.id_establecimiento ==
            id_establecimiento
        )
        .execution_options(populate_existing=True)
    )

    if establecimiento is None:
        raise HTTPException(
            status_code=404,
            detail="Establecimiento no encontrado"
        )

    if not establecimiento.activo:
        raise HTTPException(
            status_code=409,
            detail="El establecimiento está inactivo"
        )

    return establecimiento

def reactivar_imagen(
    db: Session,
    id_establecimiento: int,
    id_usuario: int,
    id_imagen: int
):

    try:

        validar_operador(
            db,
            id_establecimiento,
            id_usuario,
            ["propietario", "administrador"]
        )

        validar_establecimiento_activo(
            db,
            id_establecimiento
        )

        imagen = db.scalar(
            select(ImagenEstablecimiento)
            .where(
                ImagenEstablecimiento.id_imagen ==
                id_imagen,

                ImagenEstablecimiento.id_establecimiento ==
                id_establecimiento
            )
            .execution_options(populate_existing=True)
        )

        if imagen is None:
            raise HTTPException(
                status_code=404,
                detail="Imagen no encontrada"
            )

        if not imagen.activo:

            imagen.activo = True
            imagen.es_portada = False
            registrar_evento(
                db=db, accion=AccionAuditoria.IMAGEN_REACTIVADA,
                entidad=EntidadAuditoria.IMAGEN, id_entidad=id_imagen,
                id_usuario=id_usuario, id_establecimiento=id_establecimiento,
                detalles={"activo_anterior": False, "activo_nuevo": True}
            )

        db.commit()
        db.refresh(imagen)

        return imagen

    except Exception:

        db.rollback()
        raise
    
def reactivar_bloqueo(
    db: Session,
    id_establecimiento: int,
    id_usuario: int,
    id_bloqueo: int
):

    try:

        validar_operador(
            db,
            id_establecimiento,
            id_usuario,
            [
                "propietario",
                "administrador",
                "trabajador"
            ]
        )

        validar_establecimiento_activo(
            db,
            id_establecimiento
        )

        bloqueo = db.scalar(
            select(BloqueoHorario)
            .where(
                BloqueoHorario.id_bloqueo ==
                id_bloqueo,

                BloqueoHorario.id_establecimiento ==
                id_establecimiento
            )
            .execution_options(populate_existing=True)
        )

        if bloqueo is None:
            raise HTTPException(
                status_code=404,
                detail="Bloqueo no encontrado"
            )

        ahora = datetime.now(timezone.utc)

        if bloqueo.fecha_termino <= ahora:
            raise HTTPException(
                status_code=409,
                detail="No se puede reactivar un bloqueo vencido"
            )

        if bloqueo.id_recurso is not None:

            recurso = db.get(
                Recurso,
                bloqueo.id_recurso
            )

            if recurso is None or not recurso.activo:
                raise HTTPException(
                    status_code=409,
                    detail="El recurso está inactivo"
                )

        consulta = select(Reserva.id_reserva).where(

            Reserva.id_establecimiento ==
            id_establecimiento,

            Reserva.estado.in_(
                ["Pendiente", "Confirmada"]
            ),

            Reserva.fecha_termino > ahora,

            Reserva.fecha_inicio <
            bloqueo.fecha_termino,

            Reserva.fecha_termino >
            bloqueo.fecha_inicio
        )

        if bloqueo.id_recurso is not None:

            consulta = consulta.where(
                Reserva.id_recurso ==
                bloqueo.id_recurso
            )

        reservas_afectadas = db.scalars(
            consulta
        ).all()

        if reservas_afectadas:

            raise HTTPException(
                status_code=409,
                detail={
                    "mensaje": "El bloqueo afecta reservas activas",
                    "reservas": reservas_afectadas
                }
            )

        if not bloqueo.activo:
            bloqueo.activo = True
            registrar_evento(
                db=db, accion=AccionAuditoria.BLOQUEO_REACTIVADO,
                entidad=EntidadAuditoria.BLOQUEO, id_entidad=id_bloqueo,
                id_usuario=id_usuario, id_establecimiento=id_establecimiento,
                detalles={"activo_anterior": False, "activo_nuevo": True}
            )

        db.commit()
        db.refresh(bloqueo)

        return bloqueo

    except Exception:

        db.rollback()
        raise
    
def obtener_establecimientos_inactivos(
    db: Session,
    id_usuario: int
):

    consulta = (
        select(Establecimiento)
        .join(
            Membresia,
            Membresia.id_establecimiento ==
            Establecimiento.id_establecimiento
        )
        .where(
            Membresia.id_usuario == id_usuario,
            Membresia.rol == "propietario",
            Membresia.activo.is_(True),
            Establecimiento.activo.is_(False)
        )
        .order_by(Establecimiento.nombre)
    )

    return db.scalars(consulta).all()

def revisar_publicacion(db: Session, id_establecimiento: int):
    return revisar_publicacion_central(db, id_establecimiento)
