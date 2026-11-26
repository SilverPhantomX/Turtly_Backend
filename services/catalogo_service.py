from sqlalchemy import select, extract
from sqlalchemy.orm import Session

from models.servicio_model import Servicio
from models.recurso_model import Recurso
from models.recurso_servicio_model import RecursoServicio
from models.horario_model import HorarioRecurso


def obtener_servicios_publicos(
    db: Session,
    id_establecimiento: int
):

    duracion_horario = extract(
        "epoch",
        HorarioRecurso.hora_cierre -
        HorarioRecurso.hora_apertura
    ) / 60

    consulta = (
        select(Servicio)
        .join(
            RecursoServicio,
            RecursoServicio.id_servicio == Servicio.id_servicio
        )
        .join(
            Recurso,
            Recurso.id_recurso == RecursoServicio.id_recurso
        )
        .join(
            HorarioRecurso,
            HorarioRecurso.id_recurso == Recurso.id_recurso
        )
        .where(
            Servicio.id_establecimiento == id_establecimiento,
            Recurso.id_establecimiento == id_establecimiento,
            RecursoServicio.id_establecimiento == id_establecimiento,
            Servicio.activo.is_(True),
            Recurso.activo.is_(True),
            RecursoServicio.activo.is_(True),
            HorarioRecurso.activo.is_(True),
            duracion_horario >= Servicio.duracion_minutos
        )
        .distinct()
        .order_by(Servicio.nombre)
    )

    return db.scalars(consulta).all()


def obtener_recursos_publicos(
    db: Session,
    id_establecimiento: int,
    id_servicio: int,
    cantidad_personas: int = 1
):

    duracion_horario = extract(
        "epoch",
        HorarioRecurso.hora_cierre -
        HorarioRecurso.hora_apertura
    ) / 60

    consulta = (
        select(Recurso)
        .join(
            RecursoServicio,
            RecursoServicio.id_recurso == Recurso.id_recurso
        )
        .join(
            Servicio,
            Servicio.id_servicio == RecursoServicio.id_servicio
        )
        .join(
            HorarioRecurso,
            HorarioRecurso.id_recurso == Recurso.id_recurso
        )
        .where(
            Recurso.id_establecimiento == id_establecimiento,
            Servicio.id_establecimiento == id_establecimiento,
            RecursoServicio.id_establecimiento == id_establecimiento,
            Servicio.id_servicio == id_servicio,
            Recurso.activo.is_(True),
            Servicio.activo.is_(True),
            RecursoServicio.activo.is_(True),
            HorarioRecurso.activo.is_(True),
            Recurso.capacidad >= cantidad_personas,
            duracion_horario >= Servicio.duracion_minutos
        )
        .distinct()
        .order_by(
            Recurso.capacidad,
            Recurso.id_recurso
        )
    )

    return db.scalars(consulta).all()