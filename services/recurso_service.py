from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.recurso_model import Recurso
from models.reserva_model import Reserva
from models.establecimiento_model import Establecimiento

from schemas.recurso_schema import (
    RecursoCrear,
    RecursoCreacionMasiva,
    RecursoActualizar
)


def obtener_recursos(
    db: Session,
    id_establecimiento: int,
    incluir_inactivos: bool = False
):

    consulta = select(Recurso).where(
        Recurso.id_establecimiento == id_establecimiento
    )

    if not incluir_inactivos:
        consulta = consulta.where(
            Recurso.activo.is_(True)
        )

    consulta = consulta.order_by(Recurso.id_recurso)

    return db.scalars(consulta).all()


def obtener_recurso(
    db: Session,
    id_establecimiento: int,
    id_recurso: int
):

    consulta = select(Recurso).where(
        Recurso.id_establecimiento == id_establecimiento,
        Recurso.id_recurso == id_recurso
    )

    return db.scalar(consulta)


def crear_recurso(
    db: Session,
    id_establecimiento: int,
    datos: RecursoCrear
):

    recurso = Recurso(
        id_establecimiento=id_establecimiento,
        **datos.model_dump()
    )

    db.add(recurso)
    db.commit()
    db.refresh(recurso)

    return recurso


def crear_recursos_masivos(
    db: Session,
    id_establecimiento: int,
    datos: RecursoCreacionMasiva
):

    recursos = []

    for numero in range(
        datos.numero_inicial,
        datos.numero_inicial + datos.cantidad
    ):

        recurso = Recurso(
            id_establecimiento=id_establecimiento,
            nombre=f"{datos.prefijo} {numero}",
            tipo=datos.tipo,
            capacidad=datos.capacidad,
            descripcion=datos.descripcion
        )

        recursos.append(recurso)

    db.add_all(recursos)
    db.commit()

    for recurso in recursos:
        db.refresh(recurso)

    return recursos


def actualizar_recurso(
    db: Session,
    recurso: Recurso,
    datos: RecursoActualizar
):

    cambios = datos.model_dump(exclude_unset=True)

    for campo, valor in cambios.items():
        setattr(recurso, campo, valor)

    db.commit()
    db.refresh(recurso)

    return recurso


def tiene_reservas_activas(
    db: Session,
    id_recurso: int
) -> bool:

    consulta = select(Reserva.id_reserva).where(
        Reserva.id_recurso == id_recurso,
        Reserva.estado.in_(["Pendiente", "Confirmada"]),
        Reserva.fecha_termino > datetime.now(timezone.utc)
    ).limit(1)

    return db.scalar(consulta) is not None


def desactivar_recurso(
    db: Session,
    recurso: Recurso
):

    recurso.activo = False

    # Evitar mantener publicado un negocio sin recursos.
    db.flush()

    recursos_activos = obtener_recursos(
        db,
        recurso.id_establecimiento
    )

    if not recursos_activos:
        establecimiento = db.get(
            Establecimiento,
            recurso.id_establecimiento
        )

        establecimiento.publicado = False

    db.commit()
    db.refresh(recurso)

    return recurso