from sqlalchemy import select
from sqlalchemy.orm import Session

from models.establecimiento_model import Establecimiento


def bloquear_establecimiento(
    db: Session,
    id_establecimiento: int
):

    consulta = (
        select(Establecimiento.id_establecimiento)
        .where(
            Establecimiento.id_establecimiento ==
            id_establecimiento
        )
        .with_for_update()
    )

    return db.scalar(consulta) is not None