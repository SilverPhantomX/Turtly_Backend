from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    Response
)

from sqlalchemy.orm import Session

from database.conexion import obtener_db

from models.usuario_model import Usuario

from dependencies.auth import (
    obtener_usuario_actual,
    obtener_id_sesion_actual
)

from schemas.sesion_schema import (
    RefreshTokenSolicitud,
    TokenSesionRespuesta,
    SesionRespuesta,
    LogoutAllRespuesta
)

from services.sesion_service import (
    renovar_sesion,
    obtener_sesiones_usuario,
    revocar_sesion,
    revocar_todas_las_sesiones
)


router = APIRouter(
    prefix="/auth",
    tags=["Sesiones"]
)


@router.post(
    "/refresh",
    response_model=TokenSesionRespuesta
)
def renovar_token(
    datos: RefreshTokenSolicitud,
    db: Session = Depends(obtener_db)
):

    return renovar_sesion(
        db,
        datos.refresh_token
    )


@router.get(
    "/sesiones",
    response_model=list[SesionRespuesta]
)
def listar_sesiones(
    usuario: Usuario = Depends(
        obtener_usuario_actual
    ),
    id_actual: UUID = Depends(
        obtener_id_sesion_actual
    ),
    db: Session = Depends(obtener_db)
):

    sesiones = obtener_sesiones_usuario(
        db,
        usuario.id_usuario
    )

    return [
        SesionRespuesta.model_validate(
            sesion
        ).model_copy(
            update={
                "es_actual": (
                    sesion.id_sesion == id_actual
                )
            }
        )
        for sesion in sesiones
    ]


@router.post(
    "/logout",
    status_code=204
)
def cerrar_sesion(
    usuario: Usuario = Depends(
        obtener_usuario_actual
    ),
    id_actual: UUID = Depends(
        obtener_id_sesion_actual
    ),
    db: Session = Depends(obtener_db)
):

    revocar_sesion(
        db,
        usuario.id_usuario,
        id_actual,
        id_actual
    )

    return Response(status_code=204)


@router.post(
    "/logout-all",
    response_model=LogoutAllRespuesta
)
def cerrar_todas_las_sesiones(
    usuario: Usuario = Depends(
        obtener_usuario_actual
    ),
    id_actual: UUID = Depends(
        obtener_id_sesion_actual
    ),
    db: Session = Depends(obtener_db)
):

    cantidad = revocar_todas_las_sesiones(
        db,
        usuario.id_usuario,
        id_actual
    )

    return {
        "mensaje": "Sesiones cerradas correctamente",
        "sesiones_revocadas": cantidad
    }


@router.delete(
    "/sesiones/{id_sesion}",
    status_code=204
)
def cerrar_sesion_especifica(
    id_sesion: UUID,
    usuario: Usuario = Depends(
        obtener_usuario_actual
    ),
    id_actual: UUID = Depends(
        obtener_id_sesion_actual
    ),
    db: Session = Depends(obtener_db)
):

    revocar_sesion(
        db,
        usuario.id_usuario,
        id_sesion,
        id_actual
    )

    return Response(status_code=204)