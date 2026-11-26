from sqlalchemy.orm import Session

from models.configuracion_model import ConfiguracionEstablecimiento
from schemas.configuracion_schema import ConfiguracionActualizar


def obtener_configuracion(
    db: Session,
    id_establecimiento: int
):

    return db.get(
        ConfiguracionEstablecimiento,
        id_establecimiento
    )


def actualizar_configuracion(
    db: Session,
    configuracion: ConfiguracionEstablecimiento,
    datos: ConfiguracionActualizar
):

    cambios = datos.model_dump(exclude_unset=True)

    try:

        for campo, valor in cambios.items():
            setattr(configuracion, campo, valor)

        db.commit()

    except Exception:
        db.rollback()
        raise

    db.refresh(configuracion)

    return configuracion