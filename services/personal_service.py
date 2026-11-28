from fastapi import HTTPException

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.exc import IntegrityError

from models.usuario_model import Usuario
from models.membresia_model import Membresia
from models.establecimiento_model import Establecimiento

from schemas.personal_schema import PersonalAgregar

from services.concurrencia_service import (
    bloquear_establecimiento
)

from services.auditoria_service import (
    registrar_evento,
    AccionAuditoria,
    EntidadAuditoria
)


def obtener_personal(
    db: Session,
    id_establecimiento: int,
    incluir_inactivos: bool = False
):

    consulta = (
        select(Membresia)
        .options(joinedload(Membresia.usuario))
        .where(
            Membresia.id_establecimiento == id_establecimiento
        )
    )

    if not incluir_inactivos:
        consulta = consulta.where(
            Membresia.activo.is_(True)
        )

    consulta = consulta.order_by(
        Membresia.id_membresia
    )

    return db.scalars(consulta).all()


def obtener_integrante(
    db: Session,
    id_establecimiento: int,
    id_membresia: int
):

    consulta = (
        select(Membresia)
        .options(joinedload(Membresia.usuario))
        .where(
            Membresia.id_establecimiento == id_establecimiento,
            Membresia.id_membresia == id_membresia
        )
        .execution_options(populate_existing=True)
    )

    return db.scalar(consulta)


def validar_operador(
    db: Session,
    id_establecimiento: int,
    id_operador: int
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
        .join(
            Establecimiento,
            Establecimiento.id_establecimiento ==
            Membresia.id_establecimiento
        )
        .where(
            Membresia.id_usuario == id_operador,
            Membresia.id_establecimiento == id_establecimiento,
            Membresia.activo.is_(True),
            Usuario.activo.is_(True),
            Establecimiento.activo.is_(True),
            Membresia.rol.in_(
                ["propietario", "administrador"]
            )
        )
        .execution_options(populate_existing=True)
    )

    operador = db.scalar(consulta)

    if operador is None:
        raise HTTPException(
            status_code=403,
            detail="No tienes permisos para administrar personal"
        )

    return operador


def validar_gestion_rol(
    rol_operador: str,
    rol_integrante: str
):

    if rol_integrante == "propietario":
        raise HTTPException(
            status_code=403,
            detail="No se puede modificar al propietario"
        )

    if (
        rol_operador == "administrador"
        and rol_integrante != "trabajador"
    ):
        raise HTTPException(
            status_code=403,
            detail="Solo puedes gestionar trabajadores"
        )


def guardar_membresia(
    db: Session,
    membresia: Membresia
):

    db.commit()
    db.refresh(membresia)

    return membresia


# AGREGAR PERSONAL

def agregar_personal(
    db: Session,
    id_establecimiento: int,
    id_operador: int,
    datos: PersonalAgregar
):

    try:

        operador = validar_operador(
            db,
            id_establecimiento,
            id_operador
        )

        validar_gestion_rol(
            operador.rol,
            datos.rol
        )

        usuario = db.scalar(
            select(Usuario).where(
                Usuario.correo == str(datos.correo).lower(),
                Usuario.activo.is_(True)
            )
        )

        if usuario is None:
            raise HTTPException(
                status_code=404,
                detail="El usuario no está registrado o está inactivo"
            )

        existente = db.scalar(
            select(Membresia).where(
                Membresia.id_usuario == usuario.id_usuario,
                Membresia.id_establecimiento == id_establecimiento
            )
        )

        if existente is not None:

            if existente.activo:
                mensaje = "El usuario ya pertenece al establecimiento"
            else:
                mensaje = "La membresía existe y debe ser reactivada"

            raise HTTPException(
                status_code=409,
                detail=mensaje
            )

        membresia = Membresia(
            id_usuario=usuario.id_usuario,
            id_establecimiento=id_establecimiento,
            rol=datos.rol,
            activo=True
        )

        db.add(membresia)

        db.flush()

        registrar_evento(
            db=db,
            accion=AccionAuditoria.PERSONAL_AGREGADO,
            entidad=EntidadAuditoria.MEMBRESIA,
            id_entidad=membresia.id_membresia,
            id_usuario=id_operador,
            id_establecimiento=id_establecimiento,
            detalles={
                "id_usuario_afectado": membresia.id_usuario,
                "rol_nuevo": membresia.rol,
                "activo_nuevo": True
            }
        )

        return guardar_membresia(
            db,
            membresia
        )

    except IntegrityError:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Conflicto al registrar la membresía"
        )

    except Exception:

        db.rollback()
        raise


# CAMBIAR ROL

def cambiar_rol_personal(
    db: Session,
    id_establecimiento: int,
    id_operador: int,
    id_membresia: int,
    nuevo_rol: str
):

    try:

        operador = validar_operador(
            db,
            id_establecimiento,
            id_operador
        )

        if operador.rol != "propietario":
            raise HTTPException(
                status_code=403,
                detail="Solo el propietario puede cambiar roles"
            )

        integrante = obtener_integrante(
            db,
            id_establecimiento,
            id_membresia
        )

        if integrante is None:
            raise HTTPException(
                status_code=404,
                detail="Integrante no encontrado"
            )

        validar_gestion_rol(
            operador.rol,
            integrante.rol
        )

        if nuevo_rol not in [
            "administrador",
            "trabajador"
        ]:
            raise HTTPException(
                status_code=422,
                detail="Rol no permitido"
            )

        if not integrante.activo:
            raise HTTPException(
                status_code=409,
                detail="La membresía está inactiva"
            )

        rol_anterior = integrante.rol

        integrante.rol = nuevo_rol

        if rol_anterior != nuevo_rol:
        
            registrar_evento(
                db=db,
                accion=AccionAuditoria.PERSONAL_ROL_MODIFICADO,
                entidad=EntidadAuditoria.MEMBRESIA,
                id_entidad=integrante.id_membresia,
                id_usuario=id_operador,
                id_establecimiento=id_establecimiento,
                detalles={
                    "id_usuario_afectado": integrante.id_usuario,
                    "rol_anterior": rol_anterior,
                    "rol_nuevo": nuevo_rol
                }
            )

        return guardar_membresia(
            db,
            integrante
        )

    except Exception:

        db.rollback()
        raise


# ACTIVAR O DESACTIVAR PERSONAL

def cambiar_estado_personal(
    db: Session,
    id_establecimiento: int,
    id_operador: int,
    id_membresia: int,
    activo: bool
):

    try:

        operador = validar_operador(
            db,
            id_establecimiento,
            id_operador
        )

        integrante = obtener_integrante(
            db,
            id_establecimiento,
            id_membresia
        )

        if integrante is None:
            raise HTTPException(
                status_code=404,
                detail="Integrante no encontrado"
            )

        validar_gestion_rol(
            operador.rol,
            integrante.rol
        )

        if activo and not integrante.usuario.activo:
            raise HTTPException(
                status_code=409,
                detail="La cuenta del usuario está inactiva"
            )

        activo_anterior = integrante.activo

        integrante.activo = activo
        
        if activo_anterior != activo:
        
            accion = (
                AccionAuditoria.PERSONAL_REACTIVADO
                if activo
                else AccionAuditoria.PERSONAL_DESACTIVADO
            )
        
            registrar_evento(
                db=db,
                accion=accion,
                entidad=EntidadAuditoria.MEMBRESIA,
                id_entidad=integrante.id_membresia,
                id_usuario=id_operador,
                id_establecimiento=id_establecimiento,
                detalles={
                    "id_usuario_afectado": integrante.id_usuario,
                    "activo_anterior": activo_anterior,
                    "activo_nuevo": activo
                }
            )
        
        return guardar_membresia(
            db,
            integrante
        )

    except Exception:

        db.rollback()
        raise