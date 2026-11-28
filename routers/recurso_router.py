from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database.conexion import obtener_db
from dependencies.permisos import requerir_roles
from models.membresia_model import Membresia

from schemas.recurso_schema import (
    RecursoCrear,
    RecursoCreacionMasiva,
    RecursoActualizar,
    RecursoRespuesta
)

from services.recurso_service import (
    obtener_recursos,
    obtener_recurso,
    crear_recurso,
    crear_recursos_masivos,
    actualizar_recurso,
    tiene_reservas_activas,
    desactivar_recurso
)


router = APIRouter(
    prefix="/establecimientos/{id_establecimiento}/recursos",
    tags=["Recursos"]
)


# CONSULTAR RECURSOS

@router.get("", response_model=list[RecursoRespuesta])
def listar_recursos(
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

    return obtener_recursos(
        db,
        id_establecimiento,
        incluir_inactivos
    )


# CREAR RECURSO INDIVIDUAL

@router.post(
    "",
    response_model=RecursoRespuesta,
    status_code=status.HTTP_201_CREATED
)
def registrar_recurso(
    id_establecimiento: int,
    datos: RecursoCrear,

    membresia: Membresia = Depends(
        requerir_roles("propietario", "administrador")
    ),

    db: Session = Depends(obtener_db)
):

    try:
        return crear_recurso(
            db,
            id_establecimiento,
            datos,
            id_operador=membresia.id_usuario
        )

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="No se pudo crear el recurso. Revisa si el nombre ya existe"
        )


# CREACIÓN MASIVA

@router.post(
    "/masivo",
    response_model=list[RecursoRespuesta],
    status_code=status.HTTP_201_CREATED
)
def registrar_recursos_masivos(
    id_establecimiento: int,
    datos: RecursoCreacionMasiva,

    membresia: Membresia = Depends(
        requerir_roles("propietario", "administrador")
    ),

    db: Session = Depends(obtener_db)
):

    try:
        return crear_recursos_masivos(
            db,
            id_establecimiento,
            datos,
            id_operador=membresia.id_usuario
        )

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Conflicto al crear los recursos. Revisa los nombres existentes"
        )


# CONSULTAR RECURSO INDIVIDUAL

@router.get(
    "/{id_recurso}",
    response_model=RecursoRespuesta
)
def consultar_recurso(
    id_establecimiento: int,
    id_recurso: int,

    membresia: Membresia = Depends(
        requerir_roles(
            "propietario",
            "administrador",
            "trabajador"
        )
    ),

    db: Session = Depends(obtener_db)
):

    recurso = obtener_recurso(
        db,
        id_establecimiento,
        id_recurso
    )

    if recurso is None:
        raise HTTPException(
            status_code=404,
            detail="Recurso no encontrado"
        )

    return recurso


# EDITAR RECURSO

@router.patch(
    "/{id_recurso}",
    response_model=RecursoRespuesta
)
def editar_recurso(
    id_establecimiento: int,
    id_recurso: int,
    datos: RecursoActualizar,

    membresia: Membresia = Depends(
        requerir_roles("propietario", "administrador")
    ),

    db: Session = Depends(obtener_db)
):

    recurso = obtener_recurso(
        db,
        id_establecimiento,
        id_recurso
    )

    if recurso is None:
        raise HTTPException(
            status_code=404,
            detail="Recurso no encontrado"
        )

    cambios = datos.model_dump(exclude_unset=True)

    for campo in ("nombre", "tipo", "capacidad"):

        if campo in cambios and cambios[campo] is None:
            raise HTTPException(
                status_code=422,
                detail=f"El campo {campo} no puede ser nulo"
            )

    if (
        datos.capacidad is not None
        and datos.capacidad < recurso.capacidad
        and tiene_reservas_activas(db, id_recurso)
    ):

        raise HTTPException(
            status_code=409,
            detail="No puedes reducir la capacidad mientras existan reservas activas"
        )

    try:
        return actualizar_recurso(db, recurso, datos, id_operador=membresia.id_usuario)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Conflicto al actualizar el recurso"
        )


# DESACTIVAR RECURSO

@router.patch(
    "/{id_recurso}/desactivar",
    response_model=RecursoRespuesta
)
def desactivar_recurso_endpoint(
    id_establecimiento: int,
    id_recurso: int,

    membresia: Membresia = Depends(
        requerir_roles("propietario", "administrador")
    ),

    db: Session = Depends(obtener_db)
):

    recurso = obtener_recurso(
        db,
        id_establecimiento,
        id_recurso
    )

    if recurso is None:
        raise HTTPException(
            status_code=404,
            detail="Recurso no encontrado"
        )

    if tiene_reservas_activas(db, id_recurso):
        raise HTTPException(
            status_code=409,
            detail="El recurso tiene reservas activas"
        )

    return desactivar_recurso(db, recurso, id_operador=membresia.id_usuario)