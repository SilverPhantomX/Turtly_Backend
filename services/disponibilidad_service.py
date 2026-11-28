from sqlalchemy import func as _func_expiracion
from datetime import (
    date, datetime, time, timedelta, timezone
)

from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.recurso_model import Recurso
from models.servicio_model import Servicio
from models.recurso_servicio_model import RecursoServicio
from models.horario_model import HorarioRecurso
from models.bloqueo_model import BloqueoHorario
from models.reserva_model import Reserva


ESTADOS_OCUPADOS = ["Pendiente", "Confirmada"]


def obtener_recursos_compatibles(
    db: Session,
    id_establecimiento: int,
    id_servicio: int,
    cantidad_personas: int,
    id_recurso: int | None = None
):

    consulta = (
        select(Recurso)
        .join(RecursoServicio.recurso)
        .where(
            Recurso.id_establecimiento == id_establecimiento,
            Recurso.activo.is_(True),
            Recurso.capacidad >= cantidad_personas,
            RecursoServicio.id_servicio == id_servicio,
            RecursoServicio.activo.is_(True)
        )
    )

    if id_recurso is not None:
        consulta = consulta.where(
            Recurso.id_recurso == id_recurso
        )

    return db.scalars(
        consulta.order_by(
            Recurso.capacidad,
            Recurso.id_recurso
        )
    ).all()


def existe_conflicto(
    inicio: datetime,
    termino: datetime,
    periodos: list
) -> bool:

    return any(
        periodo_inicio < termino
        and periodo_termino > inicio
        for periodo_inicio, periodo_termino in periodos
    )


def convertir_hora_local(
    fecha_hora: datetime,
    zona: ZoneInfo
):

    candidatos = set()

    for fold in (0, 1):

        local = fecha_hora.replace(
            tzinfo=zona,
            fold=fold
        )

        utc = local.astimezone(timezone.utc)

        comprobacion = utc.astimezone(zona)

        if comprobacion.replace(tzinfo=None) == fecha_hora:
            candidatos.add(utc)

    # Evitar horas inexistentes o ambiguas
    # durante los cambios de horario.
    if len(candidatos) != 1:
        return None

    return candidatos.pop()


def calcular_disponibilidad(
    db: Session,
    establecimiento,
    servicio: Servicio,
    configuracion,
    fecha: date,
    cantidad_personas: int,
    id_recurso: int | None = None
):

    zona = ZoneInfo(establecimiento.zona_horaria)

    ahora = datetime.now(timezone.utc)

    inicio_minimo = ahora + timedelta(
        minutes=configuracion.anticipacion_minima_minutos
    )

    inicio_maximo = ahora + timedelta(
        days=configuracion.anticipacion_maxima_dias
    )

    duracion = timedelta(
        minutes=servicio.duracion_minutos
    )

    intervalo = timedelta(
        minutes=configuracion.intervalo_reserva_minutos
    )

    recursos = obtener_recursos_compatibles(
        db,
        establecimiento.id_establecimiento,
        servicio.id_servicio,
        cantidad_personas,
        id_recurso
    )

    if not recursos:
        return []

    ids_recursos = [
        recurso.id_recurso
        for recurso in recursos
    ]

    # Rango amplio para consultar los períodos
    # que podrían afectar a la fecha local.
    inicio_dia = datetime.combine(
        fecha, time.min, tzinfo=timezone.utc
    ) - timedelta(days=1)

    termino_dia = inicio_dia + timedelta(days=3)

    horarios = db.scalars(
        select(HorarioRecurso).where(
            HorarioRecurso.id_recurso.in_(ids_recursos),
            HorarioRecurso.dia_semana == fecha.isoweekday(),
            HorarioRecurso.activo.is_(True)
        )
    ).all()

    reservas = db.scalars(
        select(Reserva).where(
            Reserva.id_establecimiento ==
            establecimiento.id_establecimiento,

            Reserva.id_recurso.in_(ids_recursos),

            (Reserva.estado.in_(ESTADOS_OCUPADOS) & ((Reserva.estado == "Confirmada") | ((Reserva.fecha_inicio > _func_expiracion.statement_timestamp()) & (Reserva.fecha_expiracion.is_(None) | (Reserva.fecha_expiracion > _func_expiracion.statement_timestamp()))))),

            Reserva.fecha_inicio < termino_dia,
            Reserva.fecha_termino > inicio_dia
        )
    ).all()

    bloqueos = db.scalars(
        select(BloqueoHorario).where(
            BloqueoHorario.id_establecimiento ==
            establecimiento.id_establecimiento,

            BloqueoHorario.activo.is_(True),

            BloqueoHorario.fecha_inicio < termino_dia,
            BloqueoHorario.fecha_termino > inicio_dia
        )
    ).all()

    disponibilidad = {}

    for recurso in recursos:

        horarios_recurso = [
            horario
            for horario in horarios
            if horario.id_recurso == recurso.id_recurso
        ]

        periodos_ocupados = [
            (reserva.fecha_inicio, reserva.fecha_termino)
            for reserva in reservas
            if reserva.id_recurso == recurso.id_recurso
        ]

        periodos_ocupados.extend([
            (bloqueo.fecha_inicio, bloqueo.fecha_termino)
            for bloqueo in bloqueos
            if bloqueo.id_recurso is None
            or bloqueo.id_recurso == recurso.id_recurso
        ])

        for horario in horarios_recurso:

            apertura = datetime.combine(
                fecha,
                horario.hora_apertura
            )

            cierre = datetime.combine(
                fecha,
                horario.hora_cierre
            )

            cierre_utc = convertir_hora_local(
                cierre, zona
            )

            if cierre_utc is None:
                continue

            candidato = apertura

            while candidato < cierre:

                inicio = convertir_hora_local(
                    candidato, zona
                )

                candidato += intervalo

                if inicio is None:
                    continue

                termino = inicio + duracion

                if termino > cierre_utc:
                    continue

                if inicio < inicio_minimo:
                    continue

                if inicio > inicio_maximo:
                    continue

                if existe_conflicto(
                    inicio,
                    termino,
                    periodos_ocupados
                ):
                    continue

                if inicio not in disponibilidad:

                    disponibilidad[inicio] = {
                        "fecha_inicio": inicio.astimezone(zona),
                        "fecha_termino": termino.astimezone(zona),
                        "recursos": []
                    }

                recursos_horario = disponibilidad[inicio]["recursos"]

                if not any(
                    r["id_recurso"] == recurso.id_recurso
                    for r in recursos_horario
                ):

                    recursos_horario.append({
                        "id_recurso": recurso.id_recurso,
                        "nombre": recurso.nombre,
                        "tipo": recurso.tipo,
                        "capacidad": recurso.capacidad
                    })

    resultado = []

    for inicio in sorted(disponibilidad):

        horario = disponibilidad[inicio]

        horario["cantidad_recursos_disponibles"] = len(
            horario["recursos"]
        )

        resultado.append(horario)

    return resultado