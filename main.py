from fastapi import FastAPI
from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from database.conexion import engine
from config.settings import settings
import logging
from routers.auth_router import router as auth_router
from routers.categoria_router import router as categoria_router
from routers.establecimiento_router import router as establecimiento_router
from routers.configuracion_router import router as configuracion_router
from routers.recurso_router import router as recurso_router
from routers.servicio_router import router as servicio_router
from routers.recurso_servicio_router import router as recurso_servicio_router
from routers.horario_router import router as horario_router
from routers.bloqueo_router import router as bloqueo_router
from routers.disponibilidad_router import router as disponibilidad_router
from routers.catalogo_router import router as catalogo_router
from routers.reserva_router import (
    router as reserva_router,
    router_cliente as reserva_cliente_router
)
from routers.reserva_admin_router import router as reserva_admin_router
from routers.imagen_router import router as imagen_router
from routers.personal_router import router as personal_router
from routers.reactivacion_router import (
    router as reactivacion_router,
    router_inactivos as establecimientos_inactivos_router
)
from routers.sesion_router import router as sesion_router
from middleware.rate_limit import RateLimitMiddleware
from middleware.request_id import RequestIDMiddleware

from services.error_service import (
    configurar_manejo_errores
)
from routers import auditoria_router
import asyncio

from threading import Event

from contextlib import asynccontextmanager

from workers.expiracion_worker import (
    ejecutar_worker_expiracion
)

@asynccontextmanager
async def lifespan(app: FastAPI):

    tarea_expiracion = None

    detener = asyncio.Event()

    detener_hilo = Event()

    if (
        settings.EXPIRACION_ENABLED
        and settings.APP_ENV != "testing"
    ):

        tarea_expiracion = asyncio.create_task(
            ejecutar_worker_expiracion(
                detener,
                detener_hilo
            )
        )

    try:

        yield

    finally:

        if tarea_expiracion is not None:

            detener_hilo.set()

            detener.set()

            await tarea_expiracion


app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.APP_DEBUG,
    description="Sistema universal de reservas",
    version="0.1.0",
    lifespan=lifespan
)

app.add_middleware(
    RateLimitMiddleware,
    enabled=(
        settings.RATE_LIMIT_ENABLED
        and settings.APP_ENV != "testing"
    )
)
app.add_middleware(RequestIDMiddleware)
configurar_manejo_errores(app)

from routers.acceso_router import router as acceso_router
app.include_router(acceso_router)
app.include_router(auth_router)
app.include_router(categoria_router)
app.include_router(establecimiento_router)
app.include_router(configuracion_router)
app.include_router(recurso_router)
app.include_router(servicio_router)
app.include_router(recurso_servicio_router)
app.include_router(horario_router)
app.include_router(bloqueo_router)
app.include_router(disponibilidad_router)
app.include_router(catalogo_router)
app.include_router(reserva_router)
app.include_router(reserva_cliente_router)
app.include_router(reserva_admin_router)
app.include_router(imagen_router)
app.include_router(personal_router)
app.include_router(reactivacion_router)
app.include_router(establecimientos_inactivos_router)
app.include_router(sesion_router)
app.include_router(auditoria_router.router)


@app.get("/")
def inicio():
    return {
        "mensaje": "Bienvenido a Turtly API",
        "estado": "operativo"
    }
    
@app.get("/health/db")
def comprobar_base_datos():
    try:
        with engine.connect() as conexion:
            conexion.execute(text("SELECT 1"))

        return {
            "estado": "operativo",
            "base_datos": "conectada"
        }

    except SQLAlchemyError:
        logging.exception("Error de conexión con PostgreSQL")

        raise HTTPException(
            status_code=503,
            detail="Base de datos no disponible"
        )
