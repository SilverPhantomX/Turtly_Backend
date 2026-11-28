from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from database.conexion import obtener_db
from dependencies.auth import obtener_usuario_actual

from models.usuario_model import Usuario
from models.membresia_model import Membresia

from services.membresia_service import obtener_membresia
from services.concurrencia_service import bloquear_establecimiento


METODOS_ESCRITURA = {
    "POST",
    "PUT",
    "PATCH",
    "DELETE"
}


def requerir_roles(*roles_permitidos):

    def verificar_permiso(
        id_establecimiento: int,
        request: Request,
        usuario: Usuario = Depends(obtener_usuario_actual),
        db: Session = Depends(obtener_db)
    ) -> Membresia:

        # Primera comprobacion de permisos.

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
                detail="No tienes permisos para realizar esta accion"
            )

        # Las consultas de lectura no requieren bloqueo.

        if request.method not in METODOS_ESCRITURA:

            return membresia

        # Bloquear el establecimiento antes de modificarlo.

        if not bloquear_establecimiento(
            db,
            id_establecimiento
        ):

            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Establecimiento no disponible"
            )

        # Volver a comprobar los permisos despues del bloqueo.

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
                detail="No tienes permisos para realizar esta accion"
            )

        return membresia

    return verificar_permiso