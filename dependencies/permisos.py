from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from database.conexion import obtener_db
from dependencies.auth import obtener_usuario_actual
from models.usuario_model import Usuario
from models.membresia_model import Membresia
from services.membresia_service import obtener_membresia


def requerir_roles(*roles_permitidos):

    def verificar_permiso(
        id_establecimiento: int,
        usuario: Usuario = Depends(obtener_usuario_actual),
        db: Session = Depends(obtener_db)
    ) -> Membresia:

        membresia = obtener_membresia(
            db,
            usuario.id_usuario,
            id_establecimiento
        )

        if membresia is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes acceso a este establecimiento"
            )

        if membresia.rol not in roles_permitidos:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para realizar esta acción"
            )

        return membresia

    return verificar_permiso