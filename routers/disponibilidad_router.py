from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import (
    APIRouter, Depends, HTTPException, Query
)

from sqlalchemy.orm import Session

from database.conexion import obtener_db

from schemas.disponibilidad_schema import (
    DisponibilidadRespuesta
)

from services.establecimiento_service import (
    obtener_establecimiento_publico
)

from services.configuracion_service import (
    obtener_configuracion
)

from services.servicio_service import obtener_servicio
from services.recurso_service import obtener_recurso

from services.disponibilidad_service import (
    calcular_disponibilidad
)


router = APIRouter(
    prefix="/establecimientos/{id_establecimiento}/disponibilidad",
    tags=["Disponibilidad"]
)


@router.get(
    "",
    response_model=DisponibilidadRespuesta
)
def consultar_disponibilidad(
    id_establecimiento: int,

    id_servicio: int = Query(gt=0),

    fecha: date = Query(...),

    cantidad_personas: int = Query(default=1, gt=0),

    id_recurso: int | None = Query(default=None, gt=0),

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

    configuracion = obtener_configuracion(
        db,
        id_establecimiento
    )

    if configuracion is None:
        raise HTTPException(
            status_code=409,
            detail="El establecimiento no tiene configuración"
        )

    servicio = obtener_servicio(
        db,
        id_establecimiento,
        id_servicio
    )

    if servicio is None or not servicio.activo:
        raise HTTPException(
            status_code=404,
            detail="Servicio no encontrado o inactivo"
        )

    try:
        zona = ZoneInfo(establecimiento.zona_horaria)

    except ZoneInfoNotFoundError:
        raise HTTPException(
            status_code=409,
            detail="Zona horaria del establecimiento inválida"
        )

    ahora = datetime.now(timezone.utc)

    hoy = ahora.astimezone(zona).date()

    fecha_maxima = (
        ahora + timedelta(
            days=configuracion.anticipacion_maxima_dias
        )
    ).astimezone(zona).date()

    if fecha < hoy:
        raise HTTPException(
            status_code=422,
            detail="No puedes consultar fechas pasadas"
        )

    if fecha > fecha_maxima:
        raise HTTPException(
            status_code=422,
            detail="La fecha supera la anticipación máxima"
        )

    if (
        cantidad_personas > 1
        and not configuracion.permite_acompanantes
    ):
        raise HTTPException(
            status_code=422,
            detail="El establecimiento no permite acompañantes"
        )

    if id_recurso is not None:

        if configuracion.modo_asignacion == "automatica":
            raise HTTPException(
                status_code=422,
                detail="El establecimiento asigna recursos automáticamente"
            )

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

    horarios = calcular_disponibilidad(
        db,
        establecimiento,
        servicio,
        configuracion,
        fecha,
        cantidad_personas,
        id_recurso
    )

    # En modo automático, el cliente no necesita
    # seleccionar un recurso específico.
    if configuracion.modo_asignacion == "automatica":

        for horario in horarios:
            horario["recursos"] = []

    return {
        "id_establecimiento": id_establecimiento,
        "id_servicio": id_servicio,
        "nombre_servicio": servicio.nombre,
        "fecha": fecha,
        "duracion_minutos": servicio.duracion_minutos,
        "intervalo_minutos":
            configuracion.intervalo_reserva_minutos,
        "cantidad_personas": cantidad_personas,
        "precio": servicio.precio,
        "moneda": servicio.moneda,
        "zona_horaria": establecimiento.zona_horaria,
        "modo_asignacion": configuracion.modo_asignacion,
        "horarios": horarios
    }