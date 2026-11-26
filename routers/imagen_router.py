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

from schemas.imagen_schema import (
    ImagenCrear,
    ImagenActualizar,
    ImagenRespuesta,
    ImagenPublicaRespuesta
)

from services.establecimiento_service import (
    obtener_establecimiento_publico
)

from services.imagen_service import (
    obtener_imagenes,
    crear_imagen,
    actualizar_imagen,
    establecer_portada,
    desactivar_imagen
)


router = APIRouter(
    prefix="/establecimientos/{id_establecimiento}/imagenes",
    tags=["Imágenes"]
)


# GALERÍA PÚBLICA

@router.get(
    "",
    response_model=list[ImagenPublicaRespuesta]
)
def listar_imagenes_publicas(
    id_establecimiento: int,
    db: Session = Depends(obtener_db)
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

    return obtener_imagenes(
        db,
        id_establecimiento
    )


# GALERÍA ADMINISTRATIVA

@router.get(
    "/admin",
    response_model=list[ImagenRespuesta]
)
def listar_imagenes_admin(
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

    return obtener_imagenes(
        db,
        id_establecimiento,
        incluir_inactivas
    )


# AGREGAR IMAGEN

@router.post(
    "",
    response_model=ImagenRespuesta,
    status_code=status.HTTP_201_CREATED
)
def registrar_imagen(
    id_establecimiento: int,
    datos: ImagenCrear,

    membresia: Membresia = Depends(
        requerir_roles(
            "propietario",
            "administrador"
        )
    ),

    db: Session = Depends(obtener_db)
):

    return crear_imagen(
        db,
        id_establecimiento,
        datos
    )


# EDITAR IMAGEN

@router.patch(
    "/{id_imagen}",
    response_model=ImagenRespuesta
)
def editar_imagen(
    id_establecimiento: int,
    id_imagen: int,
    datos: ImagenActualizar,

    membresia: Membresia = Depends(
        requerir_roles(
            "propietario",
            "administrador"
        )
    ),

    db: Session = Depends(obtener_db)
):

    return actualizar_imagen(
        db,
        id_establecimiento,
        id_imagen,
        datos
    )


# CAMBIAR PORTADA

@router.patch(
    "/{id_imagen}/portada",
    response_model=ImagenRespuesta
)
def cambiar_portada(
    id_establecimiento: int,
    id_imagen: int,

    membresia: Membresia = Depends(
        requerir_roles(
            "propietario",
            "administrador"
        )
    ),

    db: Session = Depends(obtener_db)
):

    return establecer_portada(
        db,
        id_establecimiento,
        id_imagen
    )


# DESACTIVAR IMAGEN

@router.patch(
    "/{id_imagen}/desactivar",
    response_model=ImagenRespuesta
)
def eliminar_imagen(
    id_establecimiento: int,
    id_imagen: int,

    membresia: Membresia = Depends(
        requerir_roles(
            "propietario",
            "administrador"
        )
    ),

    db: Session = Depends(obtener_db)
):

    return desactivar_imagen(
        db,
        id_establecimiento,
        id_imagen
    )