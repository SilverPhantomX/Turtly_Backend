from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from models.membresia_model import Membresia
from models.establecimiento_model import Establecimiento


def obtener_membresias_usuario(
    db: Session,
    id_usuario: int
):

    consulta = (
        select(Membresia)
        .join(Membresia.establecimiento)
        .options(joinedload(Membresia.establecimiento))
        .where(
            Membresia.id_usuario == id_usuario,
            Membresia.activo.is_(True),
            Establecimiento.activo.is_(True)
        )
    )

    return db.scalars(consulta).all()


def obtener_membresia(
    db: Session,
    id_usuario: int,
    id_establecimiento: int
):

    consulta = (
        select(Membresia)
        .join(Membresia.establecimiento)
        .where(
            Membresia.id_usuario == id_usuario,
            Membresia.id_establecimiento == id_establecimiento,
            Membresia.activo.is_(True),
            Establecimiento.activo.is_(True)
        )
    )

    return db.scalar(consulta)