from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database.conexion import obtener_db
from dependencies.permisos import requerir_roles
from models.membresia_model import Membresia

from schemas.configuracion_schema import (
    ConfiguracionRespuesta,
    ConfiguracionActualizar
)

from services.configuracion_service import (
    obtener_configuracion,
    actualizar_configuracion
)


router = APIRouter(
    prefix="/establecimientos/{id_establecimiento}/configuracion",
    tags=["Configuración"]
)


@router.get(
    "",
    response_model=ConfiguracionRespuesta
)
def consultar_configuracion(
    id_establecimiento: int,

    membresia: Membresia = Depends(
        requerir_roles(
            "propietario",
            "administrador",
            "trabajador"
        )
    ),

    db: Session = Depends(obtener_db)
):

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


@router.patch(
    "",
    response_model=ConfiguracionRespuesta
)
def editar_configuracion(
    id_establecimiento: int,
    datos: ConfiguracionActualizar,

    membresia: Membresia = Depends(
        requerir_roles(
            "propietario",
            "administrador"
        )
    ),

    db: Session = Depends(obtener_db)
):

    configuracion = obtener_configuracion(
        db,
        id_establecimiento
    )

    if configuracion is None:
        raise HTTPException(
            status_code=404,
            detail="Configuración no encontrada"
        )

    cambios = datos.model_dump(exclude_unset=True)

    campos_anulables = (
        "max_reservas_activas",
        "instrucciones_reserva"
    )

    for campo, valor in cambios.items():

        if valor is None and campo not in campos_anulables:
            raise HTTPException(
                status_code=422,
                detail=f"El campo {campo} no puede ser nulo"
            )

    anticipacion_minima = cambios.get(
        "anticipacion_minima_minutos",
        configuracion.anticipacion_minima_minutos
    )

    anticipacion_maxima = cambios.get(
        "anticipacion_maxima_dias",
        configuracion.anticipacion_maxima_dias
    )

    if anticipacion_minima >= anticipacion_maxima * 1440:
        raise HTTPException(
            status_code=422,
            detail="La anticipación mínima debe ser menor a la máxima"
        )

    return actualizar_configuracion(
        db,
        configuracion,
        datos,
        id_operador=membresia.id_usuario
    )