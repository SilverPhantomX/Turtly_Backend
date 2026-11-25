from sqlalchemy import select
from sqlalchemy.orm import Session
from services.seguridad import verificar_contrasena
from models.usuario_model import Usuario
from schemas.usuario_schema import UsuarioRegistro
from services.seguridad import generar_hash

HASH_FICTICIO = generar_hash("usuario-inexistente")


def obtener_usuario_por_correo(db: Session, correo: str):
    return db.scalar(
        select(Usuario).where(Usuario.correo == correo.lower())
    )


def crear_usuario(db: Session, datos: UsuarioRegistro):
    usuario = Usuario(
        nombre=datos.nombre.strip(),
        correo=datos.correo.lower(),
        contrasena_hash=generar_hash(datos.contrasena)
    )

    db.add(usuario)
    db.commit()
    db.refresh(usuario)

    return usuario

def autenticar_usuario(
    db: Session,
    correo: str,
    contrasena: str
):
    usuario = obtener_usuario_por_correo(db, correo)

    hash_actual = (
        usuario.contrasena_hash
        if usuario
        else HASH_FICTICIO
    )

    contrasena_valida = verificar_contrasena(
        contrasena,
        hash_actual
    )

    if not usuario or not contrasena_valida:
        return None

    if not usuario.activo:
        return None

    return usuario