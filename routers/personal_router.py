from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status
)

from sqlalchemy.orm import Session

from database.conexion import obtener_db
from dependencies.permisos import requerir_roles

from models.membresia_model import Membresia

from schemas.personal_schema import (
    PersonalAgregar,
    PersonalRolActualizar,
    PersonalRespuesta
)

from services.personal_service import (
    obtener_personal,
    obtener_integrante,
    agregar_personal,
    cambiar_rol_personal,
    cambiar_estado_personal
)


router = APIRouter(
    prefix="/establecimientos/{id_establecimiento}/personal",
    tags=["Gestión de personal"]
)


# LISTAR PERSONAL

@router.get(
    "",
    response_model=list[PersonalRespuesta]
)
def listar_personal(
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

    return obtener_personal(
        db,
        id_establecimiento,
        incluir_inactivos
    )


# CONSULTAR INTEGRANTE

@router.get(
    "/{id_membresia}",
    response_model=PersonalRespuesta
)
def consultar_integrante(
    id_establecimiento: int,
    id_membresia: int,

    membresia: Membresia = Depends(
        requerir_roles(
            "propietario",
            "administrador",
            "trabajador"
        )
    ),

    db: Session = Depends(obtener_db)
):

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

    return integrante


# INCORPORAR PERSONAL

@router.post(
    "",
    response_model=PersonalRespuesta,
    status_code=status.HTTP_201_CREATED
)
def registrar_personal(
    id_establecimiento: int,
    datos: PersonalAgregar,

    membresia: Membresia = Depends(
        requerir_roles(
            "propietario",
            "administrador"
        )
    ),

    db: Session = Depends(obtener_db)
):

    return agregar_personal(
        db,
        id_establecimiento,
        membresia.id_usuario,
        datos
    )


# CAMBIAR ROL

@router.patch(
    "/{id_membresia}/rol",
    response_model=PersonalRespuesta
)
def actualizar_rol(
    id_establecimiento: int,
    id_membresia: int,
    datos: PersonalRolActualizar,

    membresia: Membresia = Depends(
        requerir_roles("propietario")
    ),

    db: Session = Depends(obtener_db)
):

    return cambiar_rol_personal(
        db,
        id_establecimiento,
        membresia.id_usuario,
        id_membresia,
        datos.rol
    )


# DESACTIVAR PERSONAL

@router.patch(
    "/{id_membresia}/desactivar",
    response_model=PersonalRespuesta
)
def desactivar_personal(
    id_establecimiento: int,
    id_membresia: int,

    membresia: Membresia = Depends(
        requerir_roles(
            "propietario",
            "administrador"
        )
    ),

    db: Session = Depends(obtener_db)
):

    return cambiar_estado_personal(
        db,
        id_establecimiento,
        membresia.id_usuario,
        id_membresia,
        False
    )


# REACTIVAR PERSONAL

@router.patch(
    "/{id_membresia}/reactivar",
    response_model=PersonalRespuesta
)
def reactivar_personal(
    id_establecimiento: int,
    id_membresia: int,

    membresia: Membresia = Depends(
        requerir_roles(
            "propietario",
            "administrador"
        )
    ),

    db: Session = Depends(obtener_db)
):

    return cambiar_estado_personal(
        db,
        id_establecimiento,
        membresia.id_usuario,
        id_membresia,
        True
    )