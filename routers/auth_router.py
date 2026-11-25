from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from schemas.membresia_schema import MembresiaRespuesta
from services.membresia_service import obtener_membresias_usuario

from dependencies.auth import obtener_usuario_actual
from models.usuario_model import Usuario

from database.conexion import obtener_db
from schemas.usuario_schema import UsuarioRegistro, UsuarioRespuesta
from services.usuario_service import (
    obtener_usuario_por_correo,
    crear_usuario
)
from schemas.usuario_schema import (
    UsuarioLogin,
    TokenRespuesta
)
from services.usuario_service import autenticar_usuario
from services.seguridad import generar_token

router = APIRouter(
    prefix="/auth",
    tags=["Autenticación"]
)


@router.post(
    "/registro",
    response_model=UsuarioRespuesta,
    status_code=status.HTTP_201_CREATED
)
def registrar_usuario(
    datos: UsuarioRegistro,
    db: Session = Depends(obtener_db)
):

    if len(datos.nombre.strip()) < 2:
        raise HTTPException(
            status_code=422,
            detail="El nombre no es válido"
        )

    usuario_existente = obtener_usuario_por_correo(
        db, datos.correo
    )

    if usuario_existente:
        raise HTTPException(
            status_code=409,
            detail="El correo ya está registrado"
        )

    try:
        return crear_usuario(db, datos)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="No se pudo registrar el usuario por un conflicto de datos"
        )
        
@router.post(
    "/login",
    response_model=TokenRespuesta
)
def iniciar_sesion(
    datos: UsuarioLogin,
    db: Session = Depends(obtener_db)
):

    usuario = autenticar_usuario(
        db,
        datos.correo,
        datos.contrasena
    )

    if usuario is None:
        raise HTTPException(
            status_code=401,
            detail="Correo o contraseña incorrectos",
            headers={"WWW-Authenticate": "Bearer"}
        )

    token = generar_token(usuario.id_usuario)

    return TokenRespuesta(
        access_token=token,
        token_type="bearer"
    )
    
@router.get(
    "/perfil",
    response_model=UsuarioRespuesta
)
def obtener_perfil(
    usuario: Usuario = Depends(obtener_usuario_actual)
):
    return usuario

@router.get(
    "/mis-establecimientos",
    response_model=list[MembresiaRespuesta]
)
def obtener_mis_establecimientos(
    usuario: Usuario = Depends(obtener_usuario_actual),
    db: Session = Depends(obtener_db)
):

    return obtener_membresias_usuario(
        db,
        usuario.id_usuario
    )