from sqlalchemy import select
from sqlalchemy.orm import Session

from models.categoria_model import Categoria


def obtener_categorias(db: Session):

    consulta = (
        select(Categoria)
        .where(Categoria.activo.is_(True))
        .order_by(Categoria.nombre)
    )

    return db.scalars(consulta).all()


def obtener_categoria(db: Session, id_categoria: int):

    consulta = (
        select(Categoria)
        .where(
            Categoria.id_categoria == id_categoria,
            Categoria.activo.is_(True)
        )
    )

    return db.scalar(consulta)