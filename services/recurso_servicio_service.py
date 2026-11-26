from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from models.recurso_servicio_model import RecursoServicio
from models.reserva_model import Reserva
from models.recurso_model import Recurso
from models.servicio_model import Servicio
from models.establecimiento_model import Establecimiento


def obtener_asociaciones(
    db: Session,
    id_establecimiento: int,
    incluir_inactivas: bool = False
):

    consulta = (
        select(RecursoServicio)
        .options(
            joinedload(RecursoServicio.recurso),
            joinedload(RecursoServicio.servicio)
        )
        .where(
            RecursoServicio.id_establecimiento == id_establecimiento
        )
    )

    if not incluir_inactivas:
        consulta = consulta.where(
            RecursoServicio.activo.is_(True)
        )

    return db.scalars(
        consulta.order_by(
            RecursoServicio.id_recurso,
            RecursoServicio.id_servicio
        )
    ).all()


def obtener_asociacion(
    db: Session,
    id_establecimiento: int,
    id_recurso: int,
    id_servicio: int
):

    consulta = select(RecursoServicio).where(
        RecursoServicio.id_establecimiento == id_establecimiento,
        RecursoServicio.id_recurso == id_recurso,
        RecursoServicio.id_servicio == id_servicio
    )

    return db.scalar(consulta)


def asociar_recurso_servicio(
    db: Session,
    id_establecimiento: int,
    id_recurso: int,
    id_servicio: int
):

    asociacion = obtener_asociacion(
        db,
        id_establecimiento,
        id_recurso,
        id_servicio
    )

    if asociacion is not None:
        asociacion.activo = True

    else:
        asociacion = RecursoServicio(
            id_establecimiento=id_establecimiento,
            id_recurso=id_recurso,
            id_servicio=id_servicio,
            activo=True
        )

        db.add(asociacion)

    return asociacion


def crear_asociaciones(
    db: Session,
    id_establecimiento: int,
    ids_recursos: list[int],
    ids_servicios: list[int]
):

    asociaciones = []

    try:

        for id_recurso in sorted(set(ids_recursos)):

            for id_servicio in sorted(set(ids_servicios)):

                asociacion = asociar_recurso_servicio(
                    db,
                    id_establecimiento,
                    id_recurso,
                    id_servicio
                )

                asociaciones.append(asociacion)

        db.commit()

    except Exception:
        db.rollback()
        raise

    for asociacion in asociaciones:
        db.refresh(asociacion)

    return asociaciones


def tiene_reservas_activas(
    db: Session,
    asociacion: RecursoServicio
) -> bool:

    consulta = select(Reserva.id_reserva).where(
        Reserva.id_establecimiento == asociacion.id_establecimiento,
        Reserva.id_recurso == asociacion.id_recurso,
        Reserva.id_servicio == asociacion.id_servicio,
        Reserva.estado.in_(["Pendiente", "Confirmada"]),
        Reserva.fecha_termino > datetime.now(timezone.utc)
    ).limit(1)

    return db.scalar(consulta) is not None


def desactivar_asociacion(
    db: Session,
    asociacion: RecursoServicio
):

    asociacion.activo = False

    db.flush()

    consulta = (
        select(RecursoServicio.id_recurso)
        .join(RecursoServicio.recurso)
        .join(RecursoServicio.servicio)
        .where(
            RecursoServicio.id_establecimiento ==
            asociacion.id_establecimiento,
            RecursoServicio.activo.is_(True),
            Recurso.activo.is_(True),
            Servicio.activo.is_(True)
        )
        .limit(1)
    )

    if db.scalar(consulta) is None:

        establecimiento = db.get(
            Establecimiento,
            asociacion.id_establecimiento
        )

        establecimiento.publicado = False

    db.commit()
    db.refresh(asociacion)

    return asociacion