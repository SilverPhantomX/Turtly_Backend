from datetime import time

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.horario_model import HorarioRecurso
from models.recurso_model import Recurso


def obtener_horarios(
    db: Session,
    id_establecimiento: int,
    id_recurso: int | None = None,
    incluir_inactivos: bool = False
):

    consulta = (
        select(HorarioRecurso)
        .join(HorarioRecurso.recurso)
        .where(
            Recurso.id_establecimiento == id_establecimiento
        )
    )

    if id_recurso is not None:
        consulta = consulta.where(
            HorarioRecurso.id_recurso == id_recurso
        )

    if not incluir_inactivos:
        consulta = consulta.where(
            HorarioRecurso.activo.is_(True)
        )

    consulta = consulta.order_by(
        HorarioRecurso.id_recurso,
        HorarioRecurso.dia_semana,
        HorarioRecurso.hora_apertura
    )

    return db.scalars(consulta).all()


def obtener_horario(
    db: Session,
    id_establecimiento: int,
    id_horario: int
):

    consulta = (
        select(HorarioRecurso)
        .join(HorarioRecurso.recurso)
        .where(
            Recurso.id_establecimiento == id_establecimiento,
            HorarioRecurso.id_horario == id_horario
        )
    )

    return db.scalar(consulta)


def existe_superposicion(
    db: Session,
    id_recurso: int,
    dia_semana: int,
    hora_apertura: time,
    hora_cierre: time,
    excluir_id: int | None = None
) -> bool:

    consulta = select(HorarioRecurso.id_horario).where(
        HorarioRecurso.id_recurso == id_recurso,
        HorarioRecurso.dia_semana == dia_semana,
        HorarioRecurso.activo.is_(True),
        HorarioRecurso.hora_apertura < hora_cierre,
        HorarioRecurso.hora_cierre > hora_apertura
    )

    if excluir_id is not None:
        consulta = consulta.where(
            HorarioRecurso.id_horario != excluir_id
        )

    return db.scalar(consulta.limit(1)) is not None


def crear_horario(
    db: Session,
    id_recurso: int,
    dia_semana: int,
    hora_apertura: time,
    hora_cierre: time
):

    consulta = select(HorarioRecurso).where(
        HorarioRecurso.id_recurso == id_recurso,
        HorarioRecurso.dia_semana == dia_semana,
        HorarioRecurso.hora_apertura == hora_apertura,
        HorarioRecurso.hora_cierre == hora_cierre
    )

    existente = db.scalar(consulta)

    if existe_superposicion(
        db,
        id_recurso,
        dia_semana,
        hora_apertura,
        hora_cierre,
        excluir_id=existente.id_horario if existente else None
    ):
        raise ValueError(
            f"Existe un horario superpuesto en el recurso {id_recurso}, "
            f"día {dia_semana}"
        )

    if existente:
        existente.activo = True
        return existente

    horario = HorarioRecurso(
        id_recurso=id_recurso,
        dia_semana=dia_semana,
        hora_apertura=hora_apertura,
        hora_cierre=hora_cierre,
        activo=True
    )

    db.add(horario)

    return horario


def crear_horarios_masivos(
    db: Session,
    ids_recursos: list[int],
    dias_semana: list[int],
    hora_apertura: time,
    hora_cierre: time
):

    horarios = []

    try:

        for id_recurso in sorted(set(ids_recursos)):

            for dia in sorted(set(dias_semana)):

                horario = crear_horario(
                    db,
                    id_recurso,
                    dia,
                    hora_apertura,
                    hora_cierre
                )

                horarios.append(horario)

                db.flush()

        db.commit()

    except Exception:
        db.rollback()
        raise

    for horario in horarios:
        db.refresh(horario)

    return horarios


def actualizar_horario(
    db: Session,
    horario: HorarioRecurso,
    cambios: dict
):

    for campo, valor in cambios.items():
        setattr(horario, campo, valor)

    db.commit()
    db.refresh(horario)

    return horario


def desactivar_horario(
    db: Session,
    horario: HorarioRecurso
):

    horario.activo = False

    db.commit()
    db.refresh(horario)

    return horario