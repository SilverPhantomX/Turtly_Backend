from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from database.conexion import obtener_db
from models.usuario_model import Usuario
from services.seguridad import decodificar_token


bearer_scheme = HTTPBearer(auto_error=False)


def obtener_usuario_actual(
    credenciales: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
    db: Session = Depends(obtener_db)
) -> Usuario:

    error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token inválido o expirado",
        headers={"WWW-Authenticate": "Bearer"}
    )

    if credenciales is None:
        raise error

    id_usuario = decodificar_token(
        credenciales.credentials
    )

    if id_usuario is None:
        raise error

    usuario = db.get(Usuario, id_usuario)

    if usuario is None or not usuario.activo:
        raise error

    return usuario