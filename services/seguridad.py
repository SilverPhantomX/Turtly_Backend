from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError
import os
import jwt
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.environ["JWT_SECRET_KEY"]
ALGORITHM = os.environ["JWT_ALGORITHM"]
ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.environ["JWT_ACCESS_TOKEN_EXPIRE_MINUTES"]
)

if len(SECRET_KEY) < 32:
    raise ValueError("La clave secreta JWT es demasiado corta")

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
    
def generar_token(id_usuario: int) -> str:

    ahora = datetime.now(timezone.utc)

    expiracion = ahora + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    datos = {
        "sub": str(id_usuario),
        "iat": ahora,
        "exp": expiracion
    }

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
            options={"require": ["sub", "iat", "exp"]}
        )

        id_usuario = int(datos["sub"])

        if id_usuario <= 0:
            return None

        return id_usuario

    except (jwt.InvalidTokenError, ValueError, TypeError):
        return None