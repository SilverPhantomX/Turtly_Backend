from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from database.conexion import obtener_db

from schemas.usuario_schema import (
    UsuarioRegistro,
    UsuarioLogin,
    UsuarioRespuesta
)

from schemas.membresia_schema import MembresiaRespuesta
from schemas.sesion_schema import TokenSesionRespuesta

from services.usuario_service import (
    crear_usuario,
    autenticar_usuario,
    obtener_usuario_por_correo
)

from services.membresia_service import obtener_membresias_usuario
from services.sesion_service import crear_sesion

from dependencies.auth import obtener_usuario_actual
from models.usuario_model import Usuario


router = APIRouter(
    prefix="/auth",
    tags=["Autenticacion"]
)


# REGISTRO DE USUARIO

@router.post(
    "/registro",
    response_model=UsuarioRespuesta,
    status_code=201
)
def registro(
    datos: UsuarioRegistro,
    db: Session = Depends(obtener_db)
):

    usuario_existente = obtener_usuario_por_correo(
        db,
        datos.correo
    )

    if usuario_existente:

        raise HTTPException(
            status_code=409,
            detail="El correo ya esta registrado"
        )

    return crear_usuario(db, datos)


# INICIO DE SESION

@router.post(
    "/login",
    response_model=TokenSesionRespuesta
)
def login(
    datos: UsuarioLogin,
    request: Request,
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
            detail="Credenciales incorrectas"
        )

    return crear_sesion(
        db=db,
        id_usuario=usuario.id_usuario,
        dispositivo=request.headers.get("User-Agent")
    )


# PERFIL DEL USUARIO

@router.get(
    "/perfil",
    response_model=UsuarioRespuesta
)
def perfil(
    usuario: Usuario = Depends(obtener_usuario_actual)
):

    return usuario


# ESTABLECIMIENTOS DEL USUARIO

@router.get(
    "/mis-establecimientos",
    response_model=list[MembresiaRespuesta]
)
def mis_establecimientos(
    usuario: Usuario = Depends(obtener_usuario_actual),
    db: Session = Depends(obtener_db)
):

    return obtener_membresias_usuario(
        db,
        usuario.id_usuario
    )