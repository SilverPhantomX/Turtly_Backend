from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from models.reserva_model import Reserva

from fastapi import HTTPException
from services.establecimiento_service import bloquear_establecimiento_activo, revisar_publicacion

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

    _, recurso = bloquear_recurso_horario(db, id_recurso)
    if not recurso.activo:
        raise HTTPException(409, "El recurso está inactivo")
    validar_franja(dia_semana, hora_apertura, hora_cierre)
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
        db.refresh(existente)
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


def actualizar_horario(db: Session, horario: HorarioRecurso, cambios: dict):
    try:
        establecimiento, recurso = bloquear_recurso_horario(db, horario.id_recurso)
        db.refresh(horario)
        if not recurso.activo or not horario.activo:
            raise HTTPException(409, "El recurso o el horario está inactivo")
        dia = cambios.get("dia_semana", horario.dia_semana)
        apertura = cambios.get("hora_apertura", horario.hora_apertura)
        cierre = cambios.get("hora_cierre", horario.hora_cierre)
        validar_franja(dia, apertura, cierre)
        if existe_superposicion(db, horario.id_recurso, dia, apertura, cierre, excluir_id=horario.id_horario):
            raise HTTPException(409, "Existe un horario superpuesto")
        for campo, valor in cambios.items():
            setattr(horario, campo, valor)
        proteger_reservas_horario(db, establecimiento, horario.id_recurso)
        revisar_publicacion(db, establecimiento.id_establecimiento)
        db.commit()
        db.refresh(horario)
        return horario
    except Exception:
        db.rollback()
        raise


def desactivar_horario(db: Session, horario: HorarioRecurso):
    try:
        establecimiento, _ = bloquear_recurso_horario(db, horario.id_recurso)
        db.refresh(horario)
        horario.activo = False
        proteger_reservas_horario(db, establecimiento, horario.id_recurso)
        revisar_publicacion(db, establecimiento.id_establecimiento)
        db.commit()
        db.refresh(horario)
        return horario
    except Exception:
        db.rollback()
        raise


def bloquear_recurso_horario(db: Session, id_recurso: int):
    id_establecimiento = db.scalar(select(Recurso.id_establecimiento).where(Recurso.id_recurso == id_recurso))
    if id_establecimiento is None:
        raise HTTPException(404, "Recurso no encontrado")
    establecimiento = bloquear_establecimiento_activo(db, id_establecimiento)
    recurso = db.get(Recurso, id_recurso, populate_existing=True)
    return establecimiento, recurso


def validar_franja(dia, apertura, cierre):
    if dia is None or not 1 <= dia <= 7 or apertura is None or cierre is None or apertura.tzinfo is not None or cierre.tzinfo is not None or apertura >= cierre:
        raise HTTPException(422, "Horario inválido: usa horas locales sin zona horaria y cierre posterior a apertura")


def proteger_reservas_horario(db: Session, establecimiento, id_recurso: int):
    # Validar que cada reserva activa siga cubierta por una franja semanal completa.
    db.flush()
    zona = ZoneInfo(establecimiento.zona_horaria)
    franjas = db.scalars(select(HorarioRecurso).where(HorarioRecurso.id_recurso == id_recurso, HorarioRecurso.activo.is_(True))).all()
    reservas = db.scalars(select(Reserva).where(Reserva.id_recurso == id_recurso, Reserva.id_establecimiento == establecimiento.id_establecimiento, Reserva.estado.in_(["Pendiente", "Confirmada"]), Reserva.fecha_termino > datetime.now(timezone.utc))).all()
    afectadas = []
    for reserva in reservas:
        inicio = reserva.fecha_inicio.astimezone(zona)
        fin = reserva.fecha_termino.astimezone(zona)
        if not any(inicio.date() == fin.date() and h.dia_semana == inicio.isoweekday() and h.hora_apertura <= inicio.time() and fin.time() <= h.hora_cierre for h in franjas):
            afectadas.append(reserva.id_reserva)
    if afectadas:
        raise HTTPException(409, detail={"mensaje": "El cambio deja reservas activas fuera del horario", "reservas": afectadas})
