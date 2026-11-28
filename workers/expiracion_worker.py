import asyncio
import logging

from threading import Event

from sqlalchemy.orm import Session

from database.conexion import engine

from config.settings import settings

from services.expiracion_service import (
    expirar_reservas_establecimiento,
    obtener_establecimientos_con_reservas_vencidas
)


logger = logging.getLogger(
    "turtly.expiracion"
)


def procesar_expiraciones(
    limite: int = 100,
    detener: Event | None = None
) -> int:

    if detener is not None and detener.is_set():

        return 0

    # Identificar establecimientos con reservas vencidas.

    with Session(engine) as db:

        establecimientos = (
            obtener_establecimientos_con_reservas_vencidas(
                db,
                limite=limite
            )
        )

    total = 0

    # Procesar cada establecimiento por separado.

    for id_establecimiento in establecimientos:

        if detener is not None and detener.is_set():

            break

        with Session(engine) as db:

            try:

                cantidad = (
                    expirar_reservas_establecimiento(
                        db,
                        id_establecimiento
                    )
                )

                db.commit()

                total += cantidad

            except Exception as exc:

                db.rollback()

                logger.error(
                    "Error procesando expiraciones | "
                    "establecimiento=%s | tipo=%s",
                    id_establecimiento,
                    type(exc).__name__
                )

    return total


async def ejecutar_worker_expiracion(
    detener: asyncio.Event,
    detener_hilo: Event
):

    logger.info(
        "Worker de expiracion iniciado"
    )

    try:

        while not detener.is_set():

            try:

                cantidad = await asyncio.to_thread(
                    procesar_expiraciones,
                    settings.EXPIRACION_BATCH_SIZE,
                    detener_hilo
                )

                if cantidad > 0:

                    logger.info(
                        "Reservas expiradas: %s",
                        cantidad
                    )

            except Exception as exc:

                logger.error(
                    "Error en worker de expiracion | tipo=%s",
                    type(exc).__name__
                )

            try:

                await asyncio.wait_for(
                    detener.wait(),
                    timeout=(
                        settings.EXPIRACION_INTERVAL_SECONDS
                    )
                )

            except asyncio.TimeoutError:

                continue

    finally:

        logger.info(
            "Worker de expiracion detenido"
        )