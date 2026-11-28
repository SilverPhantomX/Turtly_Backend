from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import HTTPException

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy import select, update

from config.settings import settings

from models.usuario_model import Usuario
from models.sesion_model import Sesion
from models.refresh_token_model import RefreshToken

from services.seguridad import (
    generar_token,
    generar_refresh_token,
    hash_refresh_token
)
from services.auditoria_service import (
    registrar_evento,
    AccionAuditoria,
    EntidadAuditoria
)


def ahora_utc():

    return datetime.now(timezone.utc)


def sesion_invalida():

    return HTTPException(
        status_code=401,
        detail="Sesion invalida o expirada"
    )


def emitir_tokens(
    db: Session,
    sesion: Sesion
):

    ahora = ahora_utc()

    token = generar_refresh_token()

    nuevo_refresh = RefreshToken(
        id_sesion=sesion.id_sesion,
        token_hash=hash_refresh_token(token),
        fecha_creacion=ahora,
        fecha_expiracion=sesion.fecha_expiracion
    )

    db.add(nuevo_refresh)

    db.flush()

    access_token = generar_token(
        sesion.id_usuario,
        sesion.id_sesion
    )

    return {
        "access_token": access_token,
        "refresh_token": token,
        "token_type": "bearer",
        "expires_in": (
            settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )
    }


def crear_sesion(
    db: Session,
    id_usuario: int,
    dispositivo: str | None = None
):

    try:

        usuario = db.execute(
            select(Usuario)
            .where(
                Usuario.id_usuario == id_usuario
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        ).scalar_one_or_none()

        if usuario is None or not usuario.activo:

            raise sesion_invalida()

        ahora = ahora_utc()

        sesion = Sesion(
            id_usuario=id_usuario,
            dispositivo=(
                dispositivo[:200]
                if dispositivo
                else None
            ),
            fecha_creacion=ahora,
            fecha_expiracion=ahora + timedelta(
                days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS
            )
        )

        db.add(sesion)

        db.flush()

        tokens = emitir_tokens(db, sesion)

        registrar_evento(
            db=db,
            accion=AccionAuditoria.LOGIN,
            entidad=EntidadAuditoria.SESION,
            id_entidad=sesion.id_sesion,
            id_usuario=id_usuario
        )

        db.commit()

        return tokens

    except Exception:

        db.rollback()

        raise


def obtener_sesion_activa(
    db: Session,
    id_sesion: UUID,
    id_usuario: int
):

    return db.execute(
        select(Sesion)
        .where(
            Sesion.id_sesion == id_sesion,
            Sesion.id_usuario == id_usuario,
            Sesion.fecha_revocacion.is_(None),
            Sesion.fecha_expiracion > ahora_utc()
        )
        .execution_options(populate_existing=True)
    ).scalar_one_or_none()


def renovar_sesion(
    db: Session,
    refresh_token: str
):

    token_hash = hash_refresh_token(
        refresh_token
    )

    try:

        # Identificar la sesion asociada al token.

        id_sesion = db.execute(
            select(RefreshToken.id_sesion)
            .where(
                RefreshToken.token_hash == token_hash
            )
        ).scalar_one_or_none()

        if id_sesion is None:

            raise sesion_invalida()

        id_usuario = db.execute(
            select(Sesion.id_usuario)
            .where(
                Sesion.id_sesion == id_sesion
            )
        ).scalar_one_or_none()

        if id_usuario is None:

            raise sesion_invalida()

        # Bloquear primero el usuario.

        usuario = db.execute(
            select(Usuario)
            .where(
                Usuario.id_usuario == id_usuario
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        ).scalar_one_or_none()

        if usuario is None or not usuario.activo:

            raise sesion_invalida()

        # Bloquear la sesion durante la renovacion.

        sesion = db.execute(
            select(Sesion)
            .where(
                Sesion.id_sesion == id_sesion
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        ).scalar_one_or_none()

        if sesion is None:

            raise sesion_invalida()

        ahora = ahora_utc()

        if sesion.fecha_revocacion is not None:

            raise sesion_invalida()

        if sesion.fecha_expiracion <= ahora:

            raise sesion_invalida()

        # Consultar nuevamente el token
        # despues de obtener los bloqueos.

        registro = db.execute(
            select(RefreshToken)
            .where(
                RefreshToken.token_hash == token_hash,
                RefreshToken.id_sesion == id_sesion
            )
            .execution_options(populate_existing=True)
        ).scalar_one_or_none()

        if registro is None:

            raise sesion_invalida()

        # Detectar reutilizacion de un token anterior.

        if registro.fecha_utilizacion is not None:

            sesion.fecha_revocacion = ahora

            registrar_evento(
                db=db,
                accion=AccionAuditoria.TOKEN_REUTILIZADO,
                entidad=EntidadAuditoria.SESION,
                id_entidad=sesion.id_sesion
            )

            db.commit()

            raise sesion_invalida()

        if registro.fecha_expiracion <= ahora:

            raise sesion_invalida()

        # Invalidar el refresh token anterior.

        registro.fecha_utilizacion = ahora

        db.flush()

        # Generar un nuevo par de tokens.

        tokens = emitir_tokens(db, sesion)

        db.commit()

        return tokens

    except Exception:

        db.rollback()

        raise
    
def bloquear_usuario_sesiones(
    db: Session,
    id_usuario: int
):

    usuario = db.execute(
        select(Usuario)
        .where(
            Usuario.id_usuario == id_usuario
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    ).scalar_one_or_none()

    if usuario is None or not usuario.activo:

        raise sesion_invalida()

    return usuario

def obtener_sesiones_usuario(
    db: Session,
    id_usuario: int
):

    return db.execute(
        select(Sesion)
        .where(
            Sesion.id_usuario == id_usuario,
            Sesion.fecha_revocacion.is_(None),
            Sesion.fecha_expiracion > ahora_utc()
        )
        .order_by(
            Sesion.fecha_creacion.desc()
        )
    ).scalars().all()
    
def revocar_sesion(
    db: Session,
    id_usuario: int,
    id_sesion: UUID,
    id_sesion_actual: UUID
):

    try:

        bloquear_usuario_sesiones(
            db,
            id_usuario
        )

        actual = obtener_sesion_activa(
            db,
            id_sesion_actual,
            id_usuario
        )

        if actual is None:

            raise sesion_invalida()

        sesion = db.execute(
            select(Sesion)
            .where(
                Sesion.id_sesion == id_sesion,
                Sesion.id_usuario == id_usuario
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        ).scalar_one_or_none()

        if sesion is None:

            raise HTTPException(
                status_code=404,
                detail="Sesion no encontrada"
            )

        if sesion.fecha_revocacion is None:

            sesion.fecha_revocacion = ahora_utc()

            accion = (
                AccionAuditoria.LOGOUT
                if id_sesion == id_sesion_actual
                else AccionAuditoria.SESION_REVOCADA
            )

            registrar_evento(
                db=db,
                accion=accion,
                entidad=EntidadAuditoria.SESION,
                id_entidad=id_sesion,
                id_usuario=id_usuario
            )

        db.commit()

    except Exception:

        db.rollback()

        raise
    
def revocar_todas_las_sesiones(
    db: Session,
    id_usuario: int,
    id_sesion_actual: UUID
):

    try:

        bloquear_usuario_sesiones(
            db,
            id_usuario
        )

        actual = obtener_sesion_activa(
            db,
            id_sesion_actual,
            id_usuario
        )

        if actual is None:

            raise sesion_invalida()

        resultado = db.execute(
            update(Sesion)
            .where(
                Sesion.id_usuario == id_usuario,
                Sesion.fecha_revocacion.is_(None)
            )
            .values(
                fecha_revocacion=ahora_utc()
            )
        )

        cantidad = resultado.rowcount

        registrar_evento(
            db=db,
            accion=AccionAuditoria.LOGOUT_ALL,
            entidad=EntidadAuditoria.USUARIO,
            id_entidad=id_usuario,
            id_usuario=id_usuario,
            detalles={
                "sesiones_revocadas": cantidad
            }
        )

        db.commit()

        return cantidad

    except Exception:

        db.rollback()

        raise