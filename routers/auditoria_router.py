from typing import Annotated

from fastapi import APIRouter, Depends, Query

from pydantic import AwareDatetime

from sqlalchemy.orm import Session

from database.conexion import obtener_db

from dependencies.permisos import requerir_roles

from models.membresia_model import Membresia

from schemas.auditoria_schema import (
    AuditoriaPaginadaRespuesta
)

from services.auditoria_service import (
    AccionAuditoria,
    EntidadAuditoria,
    obtener_eventos_auditoria
)


router = APIRouter(
    prefix="/establecimientos/{id_establecimiento}/auditoria",
    tags=["Auditoría"]
)


@router.get(
    "",
    response_model=AuditoriaPaginadaRespuesta
)
def consultar_auditoria(

    id_establecimiento: int,

    accion: AccionAuditoria | None = None,

    entidad: EntidadAuditoria | None = None,

    id_entidad: str | None = Query(
        default=None,
        min_length=1,
        max_length=100
    ),

    id_usuario: int | None = Query(
        default=None,
        gt=0
    ),

    fecha_desde: Annotated[
        AwareDatetime | None,
        Query()
    ] = None,

    fecha_hasta: Annotated[
        AwareDatetime | None,
        Query()
    ] = None,

    limite: int = Query(
        default=20,
        ge=1,
        le=100
    ),

    desplazamiento: int = Query(
        default=0,
        ge=0
    ),

    membresia: Membresia = Depends(
        requerir_roles(
            "propietario",
            "administrador"
        )
    ),

    db: Session = Depends(obtener_db)
):

    return obtener_eventos_auditoria(
        db=db,
        id_establecimiento=id_establecimiento,
        accion=accion,
        entidad=entidad,
        id_entidad=id_entidad,
        id_usuario=id_usuario,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
        limite=limite,
        desplazamiento=desplazamiento
    )