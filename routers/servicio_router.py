from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database.conexion import obtener_db
from dependencies.permisos import requerir_roles
from models.membresia_model import Membresia

from schemas.servicio_schema import (
    ServicioCrear,
    ServicioActualizar,
    ServicioRespuesta
)

from services.servicio_service import (
    obtener_servicios,
    obtener_servicio,
    crear_servicio,
    actualizar_servicio,
    tiene_reservas_activas,
    desactivar_servicio
)


router = APIRouter(
    prefix="/establecimientos/{id_establecimiento}/servicios",
    tags=["Servicios"]
)


# LISTAR SERVICIOS

@router.get("", response_model=list[ServicioRespuesta])
def listar_servicios(
    id_establecimiento: int,
    incluir_inactivos: bool = False,

    membresia: Membresia = Depends(
        requerir_roles(
            "propietario",
            "administrador",
            "trabajador"
        )
    ),

    db: Session = Depends(obtener_db)
):

    return obtener_servicios(
        db,
        id_establecimiento,
        incluir_inactivos
    )


# CREAR SERVICIO

@router.post(
    "",
    response_model=ServicioRespuesta,
    status_code=status.HTTP_201_CREATED
)
def registrar_servicio(
    id_establecimiento: int,
    datos: ServicioCrear,

    membresia: Membresia = Depends(
        requerir_roles("propietario", "administrador")
    ),

    db: Session = Depends(obtener_db)
):

    try:
        return crear_servicio(
            db,
            id_establecimiento,
            datos,
            id_operador=membresia.id_usuario
        )

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Conflicto al crear el servicio. Revisa si el nombre ya existe"
        )


# CONSULTAR SERVICIO INDIVIDUAL

@router.get(
    "/{id_servicio}",
    response_model=ServicioRespuesta
)
def consultar_servicio(
    id_establecimiento: int,
    id_servicio: int,

    membresia: Membresia = Depends(
        requerir_roles(
            "propietario",
            "administrador",
            "trabajador"
        )
    ),

    db: Session = Depends(obtener_db)
):

    servicio = obtener_servicio(
        db,
        id_establecimiento,
        id_servicio
    )

    if servicio is None:
        raise HTTPException(
            status_code=404,
            detail="Servicio no encontrado"
        )

    return servicio


# EDITAR SERVICIO

@router.patch(
    "/{id_servicio}",
    response_model=ServicioRespuesta
)
def editar_servicio(
    id_establecimiento: int,
    id_servicio: int,
    datos: ServicioActualizar,

    membresia: Membresia = Depends(
        requerir_roles("propietario", "administrador")
    ),

    db: Session = Depends(obtener_db)
):

    servicio = obtener_servicio(
        db,
        id_establecimiento,
        id_servicio
    )

    if servicio is None:
        raise HTTPException(
            status_code=404,
            detail="Servicio no encontrado"
        )

    cambios = datos.model_dump(exclude_unset=True)

    for campo in (
        "nombre",
        "duracion_minutos",
        "precio",
        "moneda"
    ):

        if campo in cambios and cambios[campo] is None:
            raise HTTPException(
                status_code=422,
                detail=f"El campo {campo} no puede ser nulo"
            )

    try:
        return actualizar_servicio(db, servicio, datos, id_operador=membresia.id_usuario)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Conflicto al actualizar el servicio"
        )


# DESACTIVAR SERVICIO

@router.patch(
    "/{id_servicio}/desactivar",
    response_model=ServicioRespuesta
)
def desactivar_servicio_endpoint(
    id_establecimiento: int,
    id_servicio: int,

    membresia: Membresia = Depends(
        requerir_roles("propietario", "administrador")
    ),

    db: Session = Depends(obtener_db)
):

    servicio = obtener_servicio(
        db,
        id_establecimiento,
        id_servicio
    )

    if servicio is None:
        raise HTTPException(
            status_code=404,
            detail="Servicio no encontrado"
        )

    if tiene_reservas_activas(db, id_servicio):
        raise HTTPException(
            status_code=409,
            detail="El servicio tiene reservas activas"
        )

    return desactivar_servicio(db, servicio, id_operador=membresia.id_usuario)