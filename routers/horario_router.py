from fastapi import Depends, APIRouter, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database.conexion import obtener_db
from dependencies.permisos import requerir_roles
from models.membresia_model import Membresia

from schemas.horario_schema import (
    HorarioCrear,
    HorarioMasivo,
    HorarioActualizar,
    HorarioRespuesta
)

from services.recurso_service import obtener_recurso

from services.horario_service import (
    obtener_horarios,
    obtener_horario,
    existe_superposicion,
    crear_horarios_masivos,
    actualizar_horario,
    desactivar_horario
)


router = APIRouter(
    prefix="/establecimientos/{id_establecimiento}/horarios",
    tags=["Horarios"]
)


def validar_recurso(
    db: Session,
    id_establecimiento: int,
    id_recurso: int
):

    recurso = obtener_recurso(
        db,
        id_establecimiento,
        id_recurso
    )

    if recurso is None or not recurso.activo:
        raise HTTPException(
            status_code=404,
            detail="Recurso no encontrado o inactivo"
        )

    return recurso


# LISTAR HORARIOS

@router.get("", response_model=list[HorarioRespuesta])
def listar_horarios(
    id_establecimiento: int,
    id_recurso: int | None = None,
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

    return obtener_horarios(
        db,
        id_establecimiento,
        id_recurso,
        incluir_inactivos
    )


# CREAR HORARIO INDIVIDUAL

@router.post(
    "/recurso/{id_recurso}",
    response_model=HorarioRespuesta
)
def registrar_horario(
    id_establecimiento: int,
    id_recurso: int,
    datos: HorarioCrear,

    membresia: Membresia = Depends(
        requerir_roles("propietario", "administrador")
    ),

    db: Session = Depends(obtener_db)
):

    validar_recurso(db, id_establecimiento, id_recurso)

    try:

        horarios = crear_horarios_masivos(
            db,
            [id_recurso],
            [datos.dia_semana],
            datos.hora_apertura,
            datos.hora_cierre
        )

        return horarios[0]

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Conflicto al crear el horario"
        )


# CREACIÓN MASIVA

@router.post(
    "/masivo",
    response_model=list[HorarioRespuesta]
)
def registrar_horarios_masivos(
    id_establecimiento: int,
    datos: HorarioMasivo,

    membresia: Membresia = Depends(
        requerir_roles("propietario", "administrador")
    ),

    db: Session = Depends(obtener_db)
):

    for id_recurso in set(datos.ids_recursos):

        validar_recurso(
            db,
            id_establecimiento,
            id_recurso
        )

    try:

        return crear_horarios_masivos(
            db,
            datos.ids_recursos,
            datos.dias_semana,
            datos.hora_apertura,
            datos.hora_cierre
        )

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Conflicto al crear los horarios"
        )


# EDITAR HORARIO

@router.patch(
    "/{id_horario}",
    response_model=HorarioRespuesta
)
def editar_horario(
    id_establecimiento: int,
    id_horario: int,
    datos: HorarioActualizar,

    membresia: Membresia = Depends(
        requerir_roles("propietario", "administrador")
    ),

    db: Session = Depends(obtener_db)
):

    horario = obtener_horario(
        db,
        id_establecimiento,
        id_horario
    )

    if horario is None:
        raise HTTPException(
            status_code=404,
            detail="Horario no encontrado"
        )

    validar_recurso(
        db, id_establecimiento, horario.id_recurso
    )

    cambios = datos.model_dump(exclude_unset=True)

    if any(valor is None for valor in cambios.values()):
        raise HTTPException(
            status_code=422,
            detail="Los campos no pueden ser nulos"
        )

    dia = cambios.get(
        "dia_semana", horario.dia_semana
    )

    apertura = cambios.get(
        "hora_apertura", horario.hora_apertura
    )

    cierre = cambios.get(
        "hora_cierre", horario.hora_cierre
    )

    if cierre <= apertura:
        raise HTTPException(
            status_code=422,
            detail="La hora de cierre debe ser posterior a la apertura"
        )

    if existe_superposicion(
        db,
        horario.id_recurso,
        dia,
        apertura,
        cierre,
        excluir_id=id_horario
    ):
        raise HTTPException(
            status_code=409,
            detail="El horario se superpone con otro existente"
        )

    try:
        return actualizar_horario(db, horario, cambios)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Conflicto al actualizar el horario"
        )


# DESACTIVAR HORARIO

@router.patch(
    "/{id_horario}/desactivar",
    response_model=HorarioRespuesta
)
def desactivar_horario_endpoint(
    id_establecimiento: int,
    id_horario: int,

    membresia: Membresia = Depends(
        requerir_roles("propietario", "administrador")
    ),

    db: Session = Depends(obtener_db)
):

    horario = obtener_horario(
        db,
        id_establecimiento,
        id_horario
    )

    if horario is None:
        raise HTTPException(
            status_code=404,
            detail="Horario no encontrado"
        )

    return desactivar_horario(db, horario)