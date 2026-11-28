from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from models.membresia_model import Membresia
from models.establecimiento_model import Establecimiento
from models.usuario_model import Usuario


def obtener_membresias_usuario(
    db: Session,
    id_usuario: int
):

    consulta = (
        select(Membresia)
        .join(Membresia.establecimiento)
        .join(Membresia.usuario)
        .options(joinedload(Membresia.establecimiento))
        .where(
            Membresia.id_usuario == id_usuario,
            Membresia.activo.is_(True),
            Establecimiento.activo.is_(True),
            Usuario.activo.is_(True)
        )
        .execution_options(populate_existing=True)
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
        .join(Membresia.usuario)
        .where(
            Membresia.id_usuario == id_usuario,
            Membresia.id_establecimiento == id_establecimiento,
            Membresia.activo.is_(True),
            Establecimiento.activo.is_(True),
            Usuario.activo.is_(True)
        )
        .execution_options(populate_existing=True)
    )

    return db.scalar(consulta)