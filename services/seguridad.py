from datetime import datetime, timedelta, timezone
from uuid import uuid4, UUID

import jwt

from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError

from config.settings import settings
import secrets
import hashlib


SECRET_KEY = settings.JWT_SECRET_KEY.get_secret_value()

ALGORITHM = settings.JWT_ALGORITHM

ACCESS_TOKEN_EXPIRE_MINUTES = (
    settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
)

ISSUER = settings.JWT_ISSUER

AUDIENCE = settings.JWT_AUDIENCE

LEEWAY_SECONDS = settings.JWT_LEEWAY_SECONDS


password_hash = PasswordHash.recommended()


def generar_hash(contrasena: str) -> str:

    return password_hash.hash(contrasena)


def verificar_contrasena(
    contrasena: str,
    contrasena_hash: str
) -> bool:

    try:

        return password_hash.verify(
            contrasena,
            contrasena_hash
        )

    except (UnknownHashError, ValueError):

        return False


def generar_token(
    id_usuario: int,
    id_sesion: UUID | None = None
) -> str:

    if type(id_usuario) is not int or id_usuario <= 0:

        raise ValueError("Identificador de usuario invalido")

    ahora = datetime.now(timezone.utc)

    expiracion = ahora + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    datos = {
        "sub": str(id_usuario),
        "iat": ahora,
        "nbf": ahora,
        "exp": expiracion,
        "iss": ISSUER,
        "aud": AUDIENCE,
        "jti": str(uuid4()),
        "type": "access"
    }

    if id_sesion is not None:

        datos["sid"] = str(id_sesion)

    return jwt.encode(
        datos,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


def decodificar_token(token: str) -> int | None:

    try:

        datos = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            issuer=ISSUER,
            audience=AUDIENCE,
            leeway=LEEWAY_SECONDS,
            options={
                "require": [
                    "sub",
                    "iat",
                    "nbf",
                    "exp",
                    "iss",
                    "aud",
                    "jti",
                    "type"
                ],
                "verify_signature": True,
                "verify_exp": True,
                "verify_iat": True,
                "verify_nbf": True,
                "verify_iss": True,
                "verify_aud": True,
                "strict_aud": True
            }
        )

        if datos["type"] != "access":

            return None

        UUID(datos["jti"])

        if not all(
            type(datos[campo]) is int
            for campo in ("iat", "nbf", "exp")
        ):

            return None

        if datos["exp"] <= datos["iat"]:

            return None

        if datos["nbf"] >= datos["exp"]:

            return None

        duracion_maxima = (
            ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )

        if datos["exp"] - datos["iat"] > duracion_maxima:

            return None

        id_usuario = int(datos["sub"])

        if id_usuario <= 0:

            return None

        return id_usuario

    except (
        jwt.InvalidTokenError,
        ValueError,
        TypeError,
        AttributeError,
        OverflowError
    ):

        return None
    
def generar_refresh_token() -> str:

    return secrets.token_urlsafe(48)


def hash_refresh_token(token: str) -> str:

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def obtener_identidad_token(
    token: str
) -> tuple[int, UUID] | None:

    id_usuario = decodificar_token(token)

    if id_usuario is None:

        return None

    try:

        datos = jwt.decode(
            token,
            options={"verify_signature": False}
        )

        id_sesion = UUID(datos["sid"])

        return id_usuario, id_sesion

    except (
        jwt.InvalidTokenError,
        KeyError,
        ValueError,
        TypeError,
        AttributeError
    ):

        return None