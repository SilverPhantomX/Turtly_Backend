from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database.conexion import obtener_db
from dependencies.auth import obtener_usuario_actual

from models.usuario_model import Usuario

from schemas.horario_schema import HorarioRespuesta
from schemas.imagen_schema import ImagenRespuesta
from schemas.bloqueo_schema import BloqueoRespuesta

from services.reactivacion_service import (
    obtener_establecimientos_inactivos
)

from services.reactivacion_service import (
    reactivar_horario,
    reactivar_imagen,
    reactivar_bloqueo
)

from schemas.establecimiento_schema import (
    EstablecimientoRespuesta
)

from schemas.recurso_schema import RecursoRespuesta
from schemas.servicio_schema import ServicioRespuesta

from services.reactivacion_service import (
    cambiar_estado_establecimiento,
    reactivar_recurso,
    reactivar_servicio
)


router = APIRouter(
    prefix="/establecimientos/{id_establecimiento}",
    tags=["Reactivación y desactivación"]
)


# DESACTIVAR ESTABLECIMIENTO

@router.patch(
    "/desactivar",
    response_model=EstablecimientoRespuesta
)
def desactivar_establecimiento(
    id_establecimiento: int,
    usuario: Usuario = Depends(obtener_usuario_actual),
    db: Session = Depends(obtener_db)
):

    return cambiar_estado_establecimiento(
        db,
        id_establecimiento,
        usuario.id_usuario,
        False
    )


# REACTIVAR ESTABLECIMIENTO

@router.patch(
    "/reactivar",
    response_model=EstablecimientoRespuesta
)
def reactivar_establecimiento(
    id_establecimiento: int,
    usuario: Usuario = Depends(obtener_usuario_actual),
    db: Session = Depends(obtener_db)
):

    return cambiar_estado_establecimiento(
        db,
        id_establecimiento,
        usuario.id_usuario,
        True
    )


# REACTIVAR RECURSO

@router.patch(
    "/recursos/{id_recurso}/reactivar",
    response_model=RecursoRespuesta
)
def activar_recurso(
    id_establecimiento: int,
    id_recurso: int,
    usuario: Usuario = Depends(obtener_usuario_actual),
    db: Session = Depends(obtener_db)
):

    return reactivar_recurso(
        db,
        id_establecimiento,
        usuario.id_usuario,
        id_recurso
    )


# REACTIVAR SERVICIO

@router.patch(
    "/servicios/{id_servicio}/reactivar",
    response_model=ServicioRespuesta
)
def activar_servicio(
    id_establecimiento: int,
    id_servicio: int,
    usuario: Usuario = Depends(obtener_usuario_actual),
    db: Session = Depends(obtener_db)
):

    return reactivar_servicio(
        db,
        id_establecimiento,
        usuario.id_usuario,
        id_servicio
    )
    
@router.patch(
    "/horarios/{id_horario}/reactivar",
    response_model=HorarioRespuesta
)
def activar_horario(
    id_establecimiento: int,
    id_horario: int,

    usuario: Usuario = Depends(
        obtener_usuario_actual
    ),

    db: Session = Depends(obtener_db)
):

    return reactivar_horario(
        db,
        id_establecimiento,
        usuario.id_usuario,
        id_horario
    )
    
@router.patch(
    "/imagenes/{id_imagen}/reactivar",
    response_model=ImagenRespuesta
)
def activar_imagen(
    id_establecimiento: int,
    id_imagen: int,

    usuario: Usuario = Depends(
        obtener_usuario_actual
    ),

    db: Session = Depends(obtener_db)
):

    return reactivar_imagen(
        db,
        id_establecimiento,
        usuario.id_usuario,
        id_imagen
    )
    
@router.patch(
    "/bloqueos/{id_bloqueo}/reactivar",
    response_model=BloqueoRespuesta
)
def activar_bloqueo(
    id_establecimiento: int,
    id_bloqueo: int,

    usuario: Usuario = Depends(
        obtener_usuario_actual
    ),

    db: Session = Depends(obtener_db)
):

    return reactivar_bloqueo(
        db,
        id_establecimiento,
        usuario.id_usuario,
        id_bloqueo
    )
    
router_inactivos = APIRouter(
    prefix="/auth",
    tags=["Reactivación y desactivación"]
)


@router_inactivos.get(
    "/mis-establecimientos-inactivos",
    response_model=list[EstablecimientoRespuesta]
)
def listar_establecimientos_inactivos(
    usuario: Usuario = Depends(
        obtener_usuario_actual
    ),

    db: Session = Depends(obtener_db)
):

    return obtener_establecimientos_inactivos(
        db,
        usuario.id_usuario
    )