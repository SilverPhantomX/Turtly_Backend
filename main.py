from fastapi import FastAPI
from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from database.conexion import engine
import logging
from routers.auth_router import router as auth_router

app = FastAPI(
    title="Turtly API",
    description="Sistema universal de reservas",
    version="0.1.0"
)
app.include_router(auth_router)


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