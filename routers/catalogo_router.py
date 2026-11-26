from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from database.conexion import obtener_db

from schemas.catalogo_schema import (
    ServicioPublicoRespuesta,
    RecursoPublicoRespuesta,
    ReglasPublicasRespuesta
)

from services.establecimiento_service import (
    obtener_establecimiento_publico
)

from services.configuracion_service import obtener_configuracion
from services.servicio_service import obtener_servicio

from services.catalogo_service import (
    obtener_servicios_publicos,
    obtener_recursos_publicos
)


router = APIRouter(
    prefix="/establecimientos/{id_establecimiento}/catalogo",
    tags=["Catálogo público"]
)


def validar_establecimiento_publico(
    db: Session,
    id_establecimiento: int
):

    establecimiento = obtener_establecimiento_publico(
        db,
        id_establecimiento
    )

    if establecimiento is None:
        raise HTTPException(
            status_code=404,
            detail="Establecimiento no disponible"
        )

    return establecimiento


# CONSULTAR SERVICIOS PÚBLICOS

@router.get(
    "/servicios",
    response_model=list[ServicioPublicoRespuesta]
)
def listar_servicios_publicos(
    id_establecimiento: int,
    db: Session = Depends(obtener_db)
):

    validar_establecimiento_publico(
        db,
        id_establecimiento
    )

    return obtener_servicios_publicos(
        db,
        id_establecimiento
    )


# CONSULTAR RECURSOS COMPATIBLES

@router.get(
    "/recursos",
    response_model=list[RecursoPublicoRespuesta]
)
def listar_recursos_publicos(
    id_establecimiento: int,
    id_servicio: int = Query(gt=0),
    cantidad_personas: int = Query(default=1, gt=0),
    db: Session = Depends(obtener_db)
):

    validar_establecimiento_publico(
        db,
        id_establecimiento
    )

    configuracion = obtener_configuracion(
        db,
        id_establecimiento
    )

    if configuracion is None:
        raise HTTPException(
            status_code=409,
            detail="Configuración no disponible"
        )

    servicio = obtener_servicio(
        db,
        id_establecimiento,
        id_servicio
    )

    if servicio is None or not servicio.activo:
        raise HTTPException(
            status_code=404,
            detail="Servicio no disponible"
        )

    if configuracion.modo_asignacion == "automatica":
        raise HTTPException(
            status_code=422,
            detail="El establecimiento asigna recursos automáticamente"
        )

    if (
        cantidad_personas > 1
        and not configuracion.permite_acompanantes
    ):
        raise HTTPException(
            status_code=422,
            detail="El establecimiento no permite acompañantes"
        )

    return obtener_recursos_publicos(
        db,
        id_establecimiento,
        id_servicio,
        cantidad_personas
    )


# CONSULTAR REGLAS DE RESERVA

@router.get(
    "/reglas",
    response_model=ReglasPublicasRespuesta
)
def consultar_reglas_publicas(
    id_establecimiento: int,
    db: Session = Depends(obtener_db)
):

    validar_establecimiento_publico(
        db,
        id_establecimiento
    )

    configuracion = obtener_configuracion(
        db,
        id_establecimiento
    )

    if configuracion is None:
        raise HTTPException(
            status_code=404,
            detail="Configuración no encontrada"
        )

    return configuracion