from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from schemas.reserva_schema import ReservaCancelar
from services.reserva_service import cancelar_reserva_cliente

from database.conexion import obtener_db
from dependencies.auth import obtener_usuario_actual

from typing import Literal
from fastapi import HTTPException, Query

from schemas.reserva_schema import (
    ReservaDetalleRespuesta,
    ResumenReservasRespuesta
)

from services.reserva_service import (
    obtener_reservas_usuario,
    obtener_reserva_usuario,
    obtener_resumen_reservas
)

from models.usuario_model import Usuario

from schemas.reserva_schema import (
    ReservaCrear,
    ReservaRespuesta
)

from services.reserva_service import crear_reserva


router = APIRouter(
    prefix="/establecimientos/{id_establecimiento}/reservas",
    tags=["Reservas"]
)

router_cliente = APIRouter(
    prefix="/reservas",
    tags=["Mis reservas"]
)


@router.post(
    "",
    response_model=ReservaRespuesta,
    status_code=status.HTTP_201_CREATED
)
def registrar_reserva(
    id_establecimiento: int,
    datos: ReservaCrear,

    usuario: Usuario = Depends(
        obtener_usuario_actual
    ),

    db: Session = Depends(obtener_db)
):

    return crear_reserva(
        db,
        id_establecimiento,
        usuario.id_usuario,
        datos
    )
    
@router_cliente.get(
    "/mis-reservas",
    response_model=list[ReservaDetalleRespuesta]
)
def listar_mis_reservas(
    estado: Literal[
        "Pendiente",
        "Confirmada",
        "Cancelada",
        "Finalizada",
        "Rechazada",
        "No asistió", "Expirada"
    ] | None = None,

    solo_proximas: bool = False,

    id_establecimiento: int | None = Query(
        default=None, gt=0
    ),

    limite: int = Query(
        default=20, ge=1, le=100
    ),

    desplazamiento: int = Query(
        default=0, ge=0
    ),

    usuario: Usuario = Depends(obtener_usuario_actual),
    db: Session = Depends(obtener_db)
):

    return obtener_reservas_usuario(
        db=db,
        id_usuario=usuario.id_usuario,
        estado=estado,
        solo_proximas=solo_proximas,
        id_establecimiento=id_establecimiento,
        limite=limite,
        desplazamiento=desplazamiento
    )
    
@router_cliente.get(
    "/mis-reservas/resumen",
    response_model=ResumenReservasRespuesta
)
def consultar_resumen(
    usuario: Usuario = Depends(obtener_usuario_actual),
    db: Session = Depends(obtener_db)
):

    return obtener_resumen_reservas(
        db,
        usuario.id_usuario
    )
    
@router_cliente.get(
    "/mis-reservas/{id_reserva}",
    response_model=ReservaDetalleRespuesta
)
def consultar_mi_reserva(
    id_reserva: int,

    usuario: Usuario = Depends(obtener_usuario_actual),
    db: Session = Depends(obtener_db)
):

    reserva = obtener_reserva_usuario(
        db,
        usuario.id_usuario,
        id_reserva
    )

    if reserva is None:

        raise HTTPException(
            status_code=404,
            detail="Reserva no encontrada"
        )

    return reserva

@router_cliente.patch(
    "/mis-reservas/{id_reserva}/cancelar",
    response_model=ReservaDetalleRespuesta
)
def cancelar_mi_reserva(
    id_reserva: int,
    datos: ReservaCancelar,

    usuario: Usuario = Depends(
        obtener_usuario_actual
    ),

    db: Session = Depends(obtener_db)
):

    return cancelar_reserva_cliente(
        db,
        usuario.id_usuario,
        id_reserva,
        datos
    )