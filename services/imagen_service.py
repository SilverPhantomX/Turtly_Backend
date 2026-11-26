from fastapi import HTTPException

from sqlalchemy import select, update
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from models.imagen_model import ImagenEstablecimiento

from schemas.imagen_schema import (
    ImagenCrear,
    ImagenActualizar
)

from services.concurrencia_service import (
    bloquear_establecimiento
)


def obtener_imagenes(
    db: Session,
    id_establecimiento: int,
    incluir_inactivas: bool = False
):

    consulta = select(ImagenEstablecimiento).where(
        ImagenEstablecimiento.id_establecimiento ==
        id_establecimiento
    )

    if not incluir_inactivas:
        consulta = consulta.where(
            ImagenEstablecimiento.activo.is_(True)
        )

    consulta = consulta.order_by(
        ImagenEstablecimiento.es_portada.desc(),
        ImagenEstablecimiento.orden.asc(),
        ImagenEstablecimiento.id_imagen.asc()
    )

    return db.scalars(consulta).all()


def obtener_imagen(
    db: Session,
    id_establecimiento: int,
    id_imagen: int
):

    consulta = (
        select(ImagenEstablecimiento)
        .where(
            ImagenEstablecimiento.id_establecimiento ==
            id_establecimiento,

            ImagenEstablecimiento.id_imagen ==
            id_imagen
        )
        .execution_options(populate_existing=True)
    )

    return db.scalar(consulta)


def validar_bloqueo(
    db: Session,
    id_establecimiento: int
):

    if not bloquear_establecimiento(
        db,
        id_establecimiento
    ):
        raise HTTPException(
            status_code=404,
            detail="Establecimiento no encontrado"
        )


def quitar_portada_anterior(
    db: Session,
    id_establecimiento: int
):

    consulta = (
        update(ImagenEstablecimiento)
        .where(
            ImagenEstablecimiento.id_establecimiento ==
            id_establecimiento,

            ImagenEstablecimiento.es_portada.is_(True)
        )
        .values(es_portada=False)
    )

    db.execute(consulta)


def guardar_imagen(
    db: Session,
    imagen: ImagenEstablecimiento
):

    db.commit()
    db.refresh(imagen)

    return imagen


def crear_imagen(
    db: Session,
    id_establecimiento: int,
    datos: ImagenCrear
):

    try:

        validar_bloqueo(db, id_establecimiento)

        if datos.es_portada:

            quitar_portada_anterior(
                db,
                id_establecimiento
            )

        imagen = ImagenEstablecimiento(
            id_establecimiento=id_establecimiento,
            imagen_url=str(datos.imagen_url),
            descripcion=datos.descripcion,
            orden=datos.orden,
            es_portada=datos.es_portada,
            activo=True
        )

        db.add(imagen)

        return guardar_imagen(db, imagen)

    except IntegrityError:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Conflicto al registrar la imagen"
        )

    except Exception:

        db.rollback()
        raise


def actualizar_imagen(
    db: Session,
    id_establecimiento: int,
    id_imagen: int,
    datos: ImagenActualizar
):

    try:

        validar_bloqueo(db, id_establecimiento)

        imagen = obtener_imagen(
            db,
            id_establecimiento,
            id_imagen
        )

        if imagen is None or not imagen.activo:

            raise HTTPException(
                status_code=404,
                detail="Imagen no disponible"
            )

        cambios = datos.model_dump(
            exclude_unset=True
        )

        for campo, valor in cambios.items():

            if campo in ["imagen_url", "orden"]:

                if valor is None:
                    raise HTTPException(
                        status_code=422,
                        detail=f"{campo} no puede ser nulo"
                    )

            if campo == "imagen_url":

                valor = str(valor)

            setattr(imagen, campo, valor)

        return guardar_imagen(db, imagen)

    except Exception:

        db.rollback()
        raise


def establecer_portada(
    db: Session,
    id_establecimiento: int,
    id_imagen: int
):

    try:

        validar_bloqueo(db, id_establecimiento)

        imagen = obtener_imagen(
            db,
            id_establecimiento,
            id_imagen
        )

        if imagen is None or not imagen.activo:

            raise HTTPException(
                status_code=404,
                detail="Imagen no disponible"
            )

        quitar_portada_anterior(
            db,
            id_establecimiento
        )

        imagen.es_portada = True

        return guardar_imagen(db, imagen)

    except IntegrityError:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Conflicto al cambiar la portada"
        )

    except Exception:

        db.rollback()
        raise


def desactivar_imagen(
    db: Session,
    id_establecimiento: int,
    id_imagen: int
):

    try:

        validar_bloqueo(db, id_establecimiento)

        imagen = obtener_imagen(
            db,
            id_establecimiento,
            id_imagen
        )

        if imagen is None:

            raise HTTPException(
                status_code=404,
                detail="Imagen no encontrada"
            )

        imagen.activo = False
        imagen.es_portada = False

        return guardar_imagen(db, imagen)

    except Exception:

        db.rollback()
        raise