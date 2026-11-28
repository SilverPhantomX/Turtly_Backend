from datetime import date
from typing import Literal
from zoneinfo import ZoneInfoNotFoundError

from schemas.reserva_schema import ReservaEstadoActualizar
from services.reserva_service import actualizar_estado_reserva

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from database.conexion import obtener_db
from dependencies.permisos import requerir_roles
from models.membresia_model import Membresia
from schemas.reserva_schema import (
    ReservaAdminRespuesta, ResumenReservasAdminRespuesta, ReservaCancelar
)
from services.reserva_service import (
    obtener_reservas_establecimiento, obtener_reserva_establecimiento,
    obtener_resumen_establecimiento, cancelar_reserva_admin
)

router = APIRouter(
    prefix="/establecimientos/{id_establecimiento}/reservas/admin",
    tags=["Administración de reservas"]
)

permiso_admin = requerir_roles("propietario", "administrador", "trabajador")


@router.get("", response_model=list[ReservaAdminRespuesta])
def listar_reservas_admin(
    id_establecimiento: int,
    estado: Literal["Pendiente", "Confirmada", "Cancelada", "Finalizada", "Rechazada", "No asistió", "Expirada"] | None = None,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    id_recurso: int | None = Query(default=None, gt=0),
    id_servicio: int | None = Query(default=None, gt=0),
    solo_proximas: bool = False,
    limite: int = Query(default=20, ge=1, le=100),
    desplazamiento: int = Query(default=0, ge=0),
    membresia: Membresia = Depends(permiso_admin),
    db: Session = Depends(obtener_db)
):
    if fecha_desde and fecha_hasta and fecha_desde > fecha_hasta:
        raise HTTPException(status_code=422, detail="El rango de fechas no es válido")
    if fecha_hasta == date.max:
        raise HTTPException(status_code=422, detail="Fecha de término fuera de rango")
    try:
        return obtener_reservas_establecimiento(
            db=db, id_establecimiento=id_establecimiento,
            zona_horaria=membresia.establecimiento.zona_horaria,
            estado=estado, fecha_desde=fecha_desde, fecha_hasta=fecha_hasta,
            id_recurso=id_recurso, id_servicio=id_servicio,
            solo_proximas=solo_proximas, limite=limite, desplazamiento=desplazamiento
        )
    except ZoneInfoNotFoundError:
        raise HTTPException(status_code=409, detail="Zona horaria inválida")


@router.get("/resumen", response_model=ResumenReservasAdminRespuesta)
def consultar_resumen_admin(
    id_establecimiento: int,
    membresia: Membresia = Depends(permiso_admin),
    db: Session = Depends(obtener_db)
):
    return obtener_resumen_establecimiento(db, id_establecimiento)


@router.get("/{id_reserva}", response_model=ReservaAdminRespuesta)
def consultar_reserva_admin(
    id_establecimiento: int,
    id_reserva: int,
    membresia: Membresia = Depends(permiso_admin),
    db: Session = Depends(obtener_db)
):
    reserva = obtener_reserva_establecimiento(db, id_establecimiento, id_reserva)
    if reserva is None:
        raise HTTPException(status_code=404, detail="Reserva no encontrada")
    return reserva


@router.patch("/{id_reserva}/cancelar", response_model=ReservaAdminRespuesta)
def cancelar_reserva_administrativa(
    id_establecimiento: int,
    id_reserva: int,
    datos: ReservaCancelar,
    membresia: Membresia = Depends(permiso_admin),
    db: Session = Depends(obtener_db)
):
    return cancelar_reserva_admin(
    db,
    id_establecimiento,
    id_reserva,
    datos,
    id_operador=membresia.id_usuario
)

@router.patch(
    "/{id_reserva}/estado",
    response_model=ReservaAdminRespuesta
)
def cambiar_estado_reserva(
    id_establecimiento: int,
    id_reserva: int,
    datos: ReservaEstadoActualizar,

    membresia: Membresia = Depends(
        requerir_roles(
            "propietario",
            "administrador",
            "trabajador"
        )
    ),

    db: Session = Depends(obtener_db)
):

    return actualizar_estado_reserva(
        db,
        id_establecimiento,
        id_reserva,
        datos,
        id_operador=membresia.id_usuario
    )