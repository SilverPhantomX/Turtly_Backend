from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database.conexion import obtener_db
from dependencies.permisos import requerir_roles
from models.membresia_model import Membresia

from schemas.recurso_servicio_schema import (
    RecursoServicioCrear,
    RecursoServicioMasivo,
    RecursoServicioRespuesta
)

from services.recurso_service import obtener_recurso
from services.servicio_service import obtener_servicio

from services.recurso_servicio_service import (
    obtener_asociaciones,
    obtener_asociacion,
    crear_asociaciones,
    tiene_reservas_activas,
    desactivar_asociacion
)


router = APIRouter(
    prefix="/establecimientos/{id_establecimiento}/asociaciones",
    tags=["Asociaciones de recursos y servicios"]
)


def validar_recursos_servicios(
    db: Session,
    id_establecimiento: int,
    ids_recursos: list[int],
    ids_servicios: list[int]
):

    for id_recurso in set(ids_recursos):

        recurso = obtener_recurso(
            db,
            id_establecimiento,
            id_recurso
        )

        if recurso is None or not recurso.activo:
            raise HTTPException(
                status_code=404,
                detail=f"Recurso {id_recurso} no encontrado o inactivo"
            )

    for id_servicio in set(ids_servicios):

        servicio = obtener_servicio(
            db,
            id_establecimiento,
            id_servicio
        )

        if servicio is None or not servicio.activo:
            raise HTTPException(
                status_code=404,
                detail=f"Servicio {id_servicio} no encontrado o inactivo"
            )


# LISTAR ASOCIACIONES

@router.get(
    "",
    response_model=list[RecursoServicioRespuesta]
)
def listar_asociaciones(
    id_establecimiento: int,
    incluir_inactivas: bool = False,

    membresia: Membresia = Depends(
        requerir_roles(
            "propietario",
            "administrador",
            "trabajador"
        )
    ),

    db: Session = Depends(obtener_db)
):

    return obtener_asociaciones(
        db,
        id_establecimiento,
        incluir_inactivas
    )


# CREAR O REACTIVAR ASOCIACIÓN

@router.post(
    "",
    response_model=RecursoServicioRespuesta
)
def registrar_asociacion(
    id_establecimiento: int,
    datos: RecursoServicioCrear,

    membresia: Membresia = Depends(
        requerir_roles("propietario", "administrador")
    ),

    db: Session = Depends(obtener_db)
):

    validar_recursos_servicios(
        db,
        id_establecimiento,
        [datos.id_recurso],
        [datos.id_servicio]
    )

    try:

        asociaciones = crear_asociaciones(
            db,
            id_establecimiento,
            [datos.id_recurso],
            [datos.id_servicio]
        )

        return asociaciones[0]

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Conflicto al crear la asociación"
        )


# CREACIÓN MASIVA

@router.post(
    "/masivo",
    response_model=list[RecursoServicioRespuesta]
)
def registrar_asociaciones_masivas(
    id_establecimiento: int,
    datos: RecursoServicioMasivo,

    membresia: Membresia = Depends(
        requerir_roles("propietario", "administrador")
    ),

    db: Session = Depends(obtener_db)
):

    validar_recursos_servicios(
        db,
        id_establecimiento,
        datos.ids_recursos,
        datos.ids_servicios
    )

    try:

        return crear_asociaciones(
            db,
            id_establecimiento,
            datos.ids_recursos,
            datos.ids_servicios
        )

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Conflicto al crear las asociaciones"
        )


# DESACTIVAR ASOCIACIÓN

@router.patch(
    "/{id_recurso}/{id_servicio}/desactivar",
    response_model=RecursoServicioRespuesta
)
def desactivar_asociacion_endpoint(
    id_establecimiento: int,
    id_recurso: int,
    id_servicio: int,

    membresia: Membresia = Depends(
        requerir_roles("propietario", "administrador")
    ),

    db: Session = Depends(obtener_db)
):

    asociacion = obtener_asociacion(
        db,
        id_establecimiento,
        id_recurso,
        id_servicio
    )

    if asociacion is None:
        raise HTTPException(
            status_code=404,
            detail="Asociación no encontrada"
        )

    if tiene_reservas_activas(db, asociacion):
        raise HTTPException(
            status_code=409,
            detail="La asociación tiene reservas activas"
        )

    return desactivar_asociacion(
        db,
        asociacion
    )