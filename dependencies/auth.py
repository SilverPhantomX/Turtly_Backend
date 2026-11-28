from fastapi import Depends, HTTPException
from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)

from sqlalchemy.orm import Session

from database.conexion import obtener_db
from models.usuario_model import Usuario

from services.seguridad import obtener_identidad_token
from services.sesion_service import obtener_sesion_activa
from uuid import UUID


security = HTTPBearer(
    auto_error=False
)


def obtener_usuario_actual(
    credenciales: HTTPAuthorizationCredentials | None = (
        Depends(security)
    ),
    db: Session = Depends(obtener_db)
):

    error = HTTPException(
        status_code=401,
        detail="Credenciales invalidas o sesion expirada",
        headers={
            "WWW-Authenticate": "Bearer"
        }
    )

    if credenciales is None:

        raise error

    identidad = obtener_identidad_token(
        credenciales.credentials
    )

    if identidad is None:

        raise error

    id_usuario, id_sesion = identidad

    sesion = obtener_sesion_activa(
        db,
        id_sesion,
        id_usuario
    )

    if sesion is None:

        raise error

    usuario = db.get(
        Usuario,
        id_usuario,
        populate_existing=True
    )

    if usuario is None or not usuario.activo:

        raise error

    return usuario

def obtener_id_sesion_actual(
    credenciales: HTTPAuthorizationCredentials | None = (
        Depends(security)
    ),
    usuario: Usuario = Depends(obtener_usuario_actual)
) -> UUID:

    error = HTTPException(
        status_code=401,
        detail="Sesion invalida",
        headers={
            "WWW-Authenticate": "Bearer"
        }
    )

    if credenciales is None:

        raise error

    identidad = obtener_identidad_token(
        credenciales.credentials
    )

    if identidad is None:

        raise error

    id_usuario, id_sesion = identidad

    if id_usuario != usuario.id_usuario:

        raise error

    return id_sesion