from enum import StrEnum
from uuid import UUID

from sqlalchemy.orm import Session

from models.auditoria_model import EventoAuditoria
from middleware.request_id import obtener_request_id_actual
from datetime import datetime

from sqlalchemy import select, func

from fastapi import HTTPException


class AccionAuditoria(StrEnum):

    LOGIN = "auth.login"
    LOGOUT = "auth.logout"
    LOGOUT_ALL = "auth.logout_all"

    SESION_REVOCADA = "auth.sesion_revocada"
    TOKEN_REUTILIZADO = "auth.token_reutilizado"

    RESERVA_CREADA = "reserva.creada"
    RESERVA_CONFIRMADA = "reserva.confirmada"
    RESERVA_CANCELADA = "reserva.cancelada"
    RESERVA_RECHAZADA = "reserva.rechazada"
    RESERVA_FINALIZADA = "reserva.finalizada"
    RESERVA_NO_ASISTIO = "reserva.no_asistio"
    RESERVA_EXPIRADA = "reserva.expirada"

    PERSONAL_AGREGADO = "personal.agregado"
    PERSONAL_ROL_MODIFICADO = "personal.rol_modificado"
    PERSONAL_DESACTIVADO = "personal.desactivado"
    PERSONAL_REACTIVADO = "personal.reactivado"

    RECURSO_CREADO = "recurso.creado"
    RECURSO_MODIFICADO = "recurso.modificado"
    RECURSO_DESACTIVADO = "recurso.desactivado"
    RECURSO_REACTIVADO = "recurso.reactivado"

    SERVICIO_CREADO = "servicio.creado"
    SERVICIO_MODIFICADO = "servicio.modificado"
    SERVICIO_DESACTIVADO = "servicio.desactivado"
    SERVICIO_REACTIVADO = "servicio.reactivado"

    ESTABLECIMIENTO_CREADO = "establecimiento.creado"
    ESTABLECIMIENTO_MODIFICADO = "establecimiento.modificado"
    ESTABLECIMIENTO_PUBLICADO = "establecimiento.publicado"
    ESTABLECIMIENTO_DESPUBLICADO = "establecimiento.despublicado"
    ESTABLECIMIENTO_DESACTIVADO = "establecimiento.desactivado"
    ESTABLECIMIENTO_REACTIVADO = "establecimiento.reactivado"

    CONFIGURACION_MODIFICADA = "configuracion.modificada"
    
    HORARIO_REACTIVADO = "horario.reactivado"
    IMAGEN_REACTIVADA = "imagen.reactivada"
    BLOQUEO_REACTIVADO = "bloqueo.reactivado"

    RESERVA_INGRESO_REGISTRADO = "reserva.ingreso_registrado"


class EntidadAuditoria(StrEnum):

    USUARIO = "usuario"
    SESION = "sesion"
    RESERVA = "reserva"
    MEMBRESIA = "membresia"
    RECURSO = "recurso"
    SERVICIO = "servicio"
    ESTABLECIMIENTO = "establecimiento"
    CONFIGURACION = "configuracion"
    HORARIO = "horario"
    IMAGEN = "imagen"
    BLOQUEO = "bloqueo"

    
ESTADOS_PERMITIDOS = {
    "Expirada",
    "Pendiente",
    "Confirmada",
    "Cancelada",
    "Finalizada",
    "Rechazada",
    "No asistió"
}


ROLES_PERMITIDOS = {
    "propietario",
    "administrador",
    "trabajador"
}


CAMPOS_ENTEROS = {
    "id_usuario_afectado",
    "id_membresia",
    "id_reserva",
    "id_recurso",
    "id_servicio",
    "sesiones_revocadas"
}


CAMPOS_BOOLEANOS = {
    "activo_anterior",
    "activo_nuevo",
    "publicado_anterior",
    "publicado_nuevo",
    "confirmacion_automatica"
}


def sanitizar_detalles(
    detalles: dict | None
) -> dict:

    resultado = {}

    if not detalles:

        return resultado

    for campo, valor in detalles.items():

        if campo in (
            "estado_anterior",
            "estado_nuevo"
        ):

            if (
                isinstance(valor, str)
                and valor in ESTADOS_PERMITIDOS
            ):

                resultado[campo] = valor

        elif campo in (
            "rol_anterior",
            "rol_nuevo"
        ):

            if (
                isinstance(valor, str)
                and valor in ROLES_PERMITIDOS
            ):

                resultado[campo] = valor

        elif campo in CAMPOS_ENTEROS:

            if type(valor) is int and valor >= 0:

                resultado[campo] = valor

        elif campo in CAMPOS_BOOLEANOS:

            if type(valor) is bool:

                resultado[campo] = valor

    return resultado


def registrar_evento(
    db: Session,
    accion: AccionAuditoria,
    entidad: EntidadAuditoria,
    id_entidad: int | UUID | None = None,
    id_usuario: int | None = None,
    id_establecimiento: int | None = None,
    detalles: dict | None = None,
    request_id: UUID | str | None = None
) -> EventoAuditoria:
    if request_id is None:
        request_id = obtener_request_id_actual()

    identificador = (
        UUID(str(request_id))
        if request_id is not None
        else None
    )

    evento = EventoAuditoria(
        id_usuario=id_usuario,

        id_establecimiento=id_establecimiento,

        accion=AccionAuditoria(accion).value,

        entidad=EntidadAuditoria(entidad).value,

        id_entidad=(
            str(id_entidad)
            if id_entidad is not None
            else None
        ),

        detalles=sanitizar_detalles(detalles),

        request_id=identificador
    )

    db.add(evento)

    db.flush()

    return evento

def obtener_eventos_auditoria(
    db: Session,
    id_establecimiento: int,
    accion: AccionAuditoria | None = None,
    entidad: EntidadAuditoria | None = None,
    id_entidad: str | None = None,
    id_usuario: int | None = None,
    fecha_desde: datetime | None = None,
    fecha_hasta: datetime | None = None,
    limite: int = 20,
    desplazamiento: int = 0
):

    if (
        fecha_desde is not None
        and fecha_hasta is not None
        and fecha_desde > fecha_hasta
    ):

        raise HTTPException(
            status_code=422,
            detail="El rango de fechas no es válido"
        )

    filtros = [
        EventoAuditoria.id_establecimiento ==
        id_establecimiento
    ]

    # Excluir eventos privados de autenticación.

    filtros.append(
        ~EventoAuditoria.accion.startswith("auth.")
    )

    if accion is not None:

        filtros.append(
            EventoAuditoria.accion == accion.value
        )

    if entidad is not None:

        filtros.append(
            EventoAuditoria.entidad == entidad.value
        )

    if id_entidad is not None:

        filtros.append(
            EventoAuditoria.id_entidad == id_entidad
        )

    if id_usuario is not None:

        filtros.append(
            EventoAuditoria.id_usuario == id_usuario
        )

    if fecha_desde is not None:

        filtros.append(
            EventoAuditoria.fecha_evento >= fecha_desde
        )

    if fecha_hasta is not None:

        filtros.append(
            EventoAuditoria.fecha_evento <= fecha_hasta
        )

    # Contar todos los eventos que cumplen los filtros.

    total = db.scalar(
        select(func.count())
        .select_from(EventoAuditoria)
        .where(*filtros)
    ) or 0

    # Obtener solamente los eventos de la página.

    consulta = (
        select(EventoAuditoria)
        .where(*filtros)
        .order_by(
            EventoAuditoria.fecha_evento.desc(),
            EventoAuditoria.id_evento.desc()
        )
        .limit(limite)
        .offset(desplazamiento)
    )

    eventos = db.scalars(consulta).all()

    return {
        "total": total,
        "limite": limite,
        "desplazamiento": desplazamiento,
        "tiene_mas": (
            desplazamiento + len(eventos) < total
        ),
        "eventos": eventos
    }