from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database.conexion import obtener_db
from dependencies.auth import obtener_usuario_actual
from models.usuario_model import Usuario

from dependencies.permisos import requerir_roles
from models.membresia_model import Membresia

from schemas.establecimiento_schema import (
    RequisitosPublicacionRespuesta
)

from services.establecimiento_service import (
    verificar_requisitos_publicacion,
    cambiar_publicacion
)

from schemas.establecimiento_schema import (
    EstablecimientoActualizar
)

from services.establecimiento_service import (
    obtener_establecimiento_privado,
    actualizar_establecimiento
)

from fastapi import Query

from services.establecimiento_service import (
    obtener_establecimientos,
    obtener_establecimiento_publico
)

from schemas.establecimiento_schema import (
    EstablecimientoCrear,
    EstablecimientoRespuesta
)

from services.categoria_service import obtener_categoria
from services.establecimiento_service import crear_establecimiento


router = APIRouter(
    prefix="/establecimientos",
    tags=["Establecimientos"]
)


@router.post(
    "",
    response_model=EstablecimientoRespuesta,
    status_code=status.HTTP_201_CREATED
)
def registrar_establecimiento(
    datos: EstablecimientoCrear,
    usuario: Usuario = Depends(obtener_usuario_actual),
    db: Session = Depends(obtener_db)
):

    categoria = obtener_categoria(
        db,
        datos.id_categoria
    )

    if categoria is None:
        raise HTTPException(
            status_code=404,
            detail="Categoría no encontrada o inactiva"
        )

    return crear_establecimiento(
        db,
        datos,
        usuario.id_usuario
    )
    
@router.get(
    "",
    response_model=list[EstablecimientoRespuesta]
)
def listar_establecimientos(
    id_categoria: int | None = Query(default=None, gt=0),
    nombre: str | None = Query(default=None, max_length=150, pattern=r"^[^\x00]*$"),
    ciudad: str | None = Query(default=None, max_length=100, pattern=r"^[^\x00]*$"),
    limite: int = Query(default=20, ge=1, le=100),
    desplazamiento: int = Query(default=0, ge=0),
    db: Session = Depends(obtener_db)
):

    return obtener_establecimientos(
        db=db,
        id_categoria=id_categoria,
        nombre=nombre,
        ciudad=ciudad,
        limite=limite,
        desplazamiento=desplazamiento
    )
    
@router.get(
    "/{id_establecimiento}",
    response_model=EstablecimientoRespuesta
)
def consultar_establecimiento(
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
            detail="Establecimiento no encontrado"
        )

    return establecimiento
    
@router.get(
    "/{id_establecimiento}/admin",
    response_model=EstablecimientoRespuesta
)
def consultar_establecimiento_admin(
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

    establecimiento = obtener_establecimiento_privado(
        db,
        id_establecimiento
    )

    if establecimiento is None:
        raise HTTPException(
            status_code=404,
            detail="Establecimiento no encontrado"
        )

    return establecimiento

@router.patch(
    "/{id_establecimiento}",
    response_model=EstablecimientoRespuesta
)
def editar_establecimiento(
    id_establecimiento: int,
    datos: EstablecimientoActualizar,

    membresia: Membresia = Depends(
        requerir_roles(
            "propietario",
            "administrador"
        )
    ),

    db: Session = Depends(obtener_db)
):

    establecimiento = obtener_establecimiento_privado(
        db,
        id_establecimiento
    )

    if establecimiento is None:
        raise HTTPException(
            status_code=404,
            detail="Establecimiento no encontrado"
        )

    cambios = datos.model_dump(exclude_unset=True)

    for campo in ("nombre", "id_categoria"):

        if campo in cambios and cambios[campo] is None:
            raise HTTPException(
                status_code=422,
                detail=f"El campo {campo} no puede ser nulo"
            )

    if "id_categoria" in cambios:

        categoria = obtener_categoria(
            db,
            datos.id_categoria
        )

        if categoria is None:
            raise HTTPException(
                status_code=404,
                detail="Categoría no encontrada o inactiva"
            )

    return actualizar_establecimiento(
        db,
        establecimiento,
        datos,
        id_operador=membresia.id_usuario
    )
    
@router.get(
    "/{id_establecimiento}/requisitos-publicacion",
    response_model=RequisitosPublicacionRespuesta
)
def consultar_requisitos_publicacion(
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

    establecimiento = obtener_establecimiento_privado(
        db,
        id_establecimiento
    )

    if establecimiento is None:
        raise HTTPException(
            status_code=404,
            detail="Establecimiento no encontrado"
        )

    return verificar_requisitos_publicacion(
        db,
        establecimiento
    )
    
@router.patch(
    "/{id_establecimiento}/publicar",
    response_model=EstablecimientoRespuesta
)
def publicar_establecimiento(
    id_establecimiento: int,

    membresia: Membresia = Depends(
        requerir_roles("propietario", "administrador")
    ),

    db: Session = Depends(obtener_db)
):

    establecimiento = obtener_establecimiento_privado(
        db,
        id_establecimiento
    )

    if establecimiento is None:
        raise HTTPException(
            status_code=404,
            detail="Establecimiento no encontrado"
        )

    requisitos = verificar_requisitos_publicacion(
        db,
        establecimiento
    )

    if not requisitos["puede_publicar"]:

        raise HTTPException(
            status_code=409,
            detail={
                "mensaje": "El establecimiento no cumple los requisitos",
                "requisitos_pendientes":
                    requisitos["requisitos_pendientes"]
            }
        )

    return cambiar_publicacion(
        db,
        establecimiento,
        True,
        id_operador=membresia.id_usuario
    )
    
@router.patch(
    "/{id_establecimiento}/despublicar",
    response_model=EstablecimientoRespuesta
)
def despublicar_establecimiento(
    id_establecimiento: int,

    membresia: Membresia = Depends(
        requerir_roles("propietario", "administrador")
    ),

    db: Session = Depends(obtener_db)
):

    establecimiento = obtener_establecimiento_privado(
        db,
        id_establecimiento
    )

    if establecimiento is None:
        raise HTTPException(
            status_code=404,
            detail="Establecimiento no encontrado"
        )

    return cambiar_publicacion(
        db,
        establecimiento,
        False,
        id_operador=membresia.id_usuario
    )