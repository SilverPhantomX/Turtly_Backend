from datetime import datetime, timezone

from fastapi import (
    APIRouter, Depends, HTTPException, status
)

from services.concurrencia_service import (
    bloquear_establecimiento
)

from sqlalchemy.orm import Session

from database.conexion import obtener_db
from dependencies.permisos import requerir_roles

from models.membresia_model import Membresia

from schemas.bloqueo_schema import (
    BloqueoCrear,
    BloqueoRespuesta
)

from services.recurso_service import obtener_recurso

from services.bloqueo_service import (
    obtener_bloqueos,
    obtener_bloqueo,
    obtener_reservas_afectadas,
    crear_bloqueo,
    desactivar_bloqueo
)


router = APIRouter(
    prefix="/establecimientos/{id_establecimiento}/bloqueos",
    tags=["Bloqueos horarios"]
)


# LISTAR BLOQUEOS

@router.get(
    "",
    response_model=list[BloqueoRespuesta]
)
def listar_bloqueos(
    id_establecimiento: int,
    incluir_inactivos: bool = False,
    incluir_pasados: bool = False,

    membresia: Membresia = Depends(
        requerir_roles(
            "propietario",
            "administrador",
            "trabajador"
        )
    ),

    db: Session = Depends(obtener_db)
):

    return obtener_bloqueos(
        db,
        id_establecimiento,
        incluir_inactivos,
        incluir_pasados
    )


# CREAR BLOQUEO

@router.post(
    "",
    response_model=BloqueoRespuesta,
    status_code=status.HTTP_201_CREATED
)
def registrar_bloqueo(
    id_establecimiento: int,
    datos: BloqueoCrear,

    membresia: Membresia = Depends(
        requerir_roles(
            "propietario",
            "administrador",
            "trabajador"
        )
    ),

    db: Session = Depends(obtener_db)
):
    if not bloquear_establecimiento(
            db, id_establecimiento
        ):
            raise HTTPException(
                status_code=404,
                detail="Establecimiento no encontrado"
            )

    if datos.fecha_termino <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=422,
            detail="El bloqueo no puede haber terminado"
        )

    if datos.id_recurso is not None:

        recurso = obtener_recurso(
            db,
            id_establecimiento,
            datos.id_recurso
        )

        if recurso is None or not recurso.activo:

            raise HTTPException(
                status_code=404,
                detail="Recurso no encontrado o inactivo"
            )

    reservas = obtener_reservas_afectadas(
        db,
        id_establecimiento,
        datos
    )

    if reservas:

        raise HTTPException(
            status_code=409,
            detail={
                "mensaje": "Existen reservas afectadas por el bloqueo",
                "cantidad": len(reservas),
                "ids_reservas": [
                    reserva.id_reserva
                    for reserva in reservas
                ]
            }
        )

    return crear_bloqueo(
        db,
        id_establecimiento,
        membresia.id_usuario,
        datos
    )


# CONSULTAR BLOQUEO INDIVIDUAL

@router.get(
    "/{id_bloqueo}",
    response_model=BloqueoRespuesta
)
def consultar_bloqueo(
    id_establecimiento: int,
    id_bloqueo: int,

    membresia: Membresia = Depends(
        requerir_roles(
            "propietario",
            "administrador",
            "trabajador"
        )
    ),

    db: Session = Depends(obtener_db)
):

    bloqueo = obtener_bloqueo(
        db,
        id_establecimiento,
        id_bloqueo
    )

    if bloqueo is None:
        raise HTTPException(
            status_code=404,
            detail="Bloqueo no encontrado"
        )

    return bloqueo


# DESACTIVAR BLOQUEO

@router.patch(
    "/{id_bloqueo}/desactivar",
    response_model=BloqueoRespuesta
)
def desactivar_bloqueo_endpoint(
    id_establecimiento: int,
    id_bloqueo: int,

    membresia: Membresia = Depends(
        requerir_roles(
            "propietario",
            "administrador",
            "trabajador"
        )
    ),

    db: Session = Depends(obtener_db)
):

    bloqueo = obtener_bloqueo(
        db,
        id_establecimiento,
        id_bloqueo
    )

    if bloqueo is None:
        raise HTTPException(
            status_code=404,
            detail="Bloqueo no encontrado"
        )

    return desactivar_bloqueo(db, bloqueo)