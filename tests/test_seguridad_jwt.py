from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
import pytest

from services.seguridad import (
    generar_token,
    decodificar_token,
    SECRET_KEY,
    ALGORITHM,
    ISSUER,
    AUDIENCE,
    ACCESS_TOKEN_EXPIRE_MINUTES
)


def obtener_payload():

    ahora = datetime.now(timezone.utc)

    return {
        "sub": "1",
        "iat": ahora,
        "nbf": ahora,
        "exp": ahora + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        ),
        "iss": ISSUER,
        "aud": AUDIENCE,
        "jti": str(uuid4()),
        "type": "access"
    }


def firmar(payload):

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


def test_jwt_valido():

    token = generar_token(1)

    assert decodificar_token(token) == 1


def test_jwt_propiedades_obligatorias():

    token = generar_token(1)

    datos = jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM],
        issuer=ISSUER,
        audience=AUDIENCE
    )

    assert datos["sub"] == "1"
    assert datos["iss"] == ISSUER
    assert datos["aud"] == AUDIENCE
    assert datos["type"] == "access"

    assert "iat" in datos
    assert "exp" in datos
    assert "nbf" in datos
    assert "jti" in datos


def test_jwt_duracion():

    token = generar_token(1)

    datos = jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM],
        issuer=ISSUER,
        audience=AUDIENCE
    )

    assert datos["exp"] - datos["iat"] == (
        ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )


def test_jwt_identificadores_unicos():

    primero = generar_token(1)
    segundo = generar_token(1)

    assert primero != segundo

    datos1 = jwt.decode(
        primero,
        options={"verify_signature": False}
    )

    datos2 = jwt.decode(
        segundo,
        options={"verify_signature": False}
    )

    assert datos1["jti"] != datos2["jti"]


def test_jwt_expirado():

    payload = obtener_payload()

    ahora = datetime.now(timezone.utc)

    payload["iat"] = ahora - timedelta(minutes=30)
    payload["nbf"] = payload["iat"]
    payload["exp"] = ahora - timedelta(minutes=1)

    assert decodificar_token(firmar(payload)) is None


def test_jwt_emisor_invalido():

    payload = obtener_payload()

    payload["iss"] = "otro-servidor"

    assert decodificar_token(firmar(payload)) is None


def test_jwt_destinatario_invalido():

    payload = obtener_payload()

    payload["aud"] = "otra-api"

    assert decodificar_token(firmar(payload)) is None


def test_jwt_tipo_invalido():

    payload = obtener_payload()

    payload["type"] = "refresh"

    assert decodificar_token(firmar(payload)) is None


def test_jwt_no_valido_todavia():

    payload = obtener_payload()

    ahora = datetime.now(timezone.utc)

    payload["nbf"] = ahora + timedelta(minutes=5)

    assert decodificar_token(firmar(payload)) is None


def test_jwt_emision_futura():

    payload = obtener_payload()

    payload["iat"] = (
        datetime.now(timezone.utc)
        + timedelta(minutes=5)
    )

    assert decodificar_token(firmar(payload)) is None


def test_jwt_firma_incorrecta():

    token = jwt.encode(
        obtener_payload(),
        "clave-incorrecta-de-prueba-" * 2,
        algorithm=ALGORITHM
    )

    assert decodificar_token(token) is None


def test_jwt_algoritmo_no_permitido():

    token = jwt.encode(
        obtener_payload(),
        "clave-de-prueba-" * 5,
        algorithm="HS512"
    )

    assert decodificar_token(token) is None


def test_jwt_sin_firma():

    token = jwt.encode(
        obtener_payload(),
        key="",
        algorithm="none"
    )

    assert decodificar_token(token) is None


def test_jwt_duracion_excesiva():

    payload = obtener_payload()

    payload["exp"] = payload["iat"] + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES + 10
    )

    assert decodificar_token(firmar(payload)) is None


def test_jwt_jti_invalido():

    payload = obtener_payload()

    payload["jti"] = "identificador-invalido"

    assert decodificar_token(firmar(payload)) is None


@pytest.mark.parametrize(
    "campo",
    [
        "sub",
        "iat",
        "nbf",
        "exp",
        "iss",
        "aud",
        "jti",
        "type"
    ]
)
def test_jwt_propiedad_faltante(campo):

    payload = obtener_payload()

    payload.pop(campo)

    assert decodificar_token(firmar(payload)) is None


@pytest.mark.parametrize(
    "identificador",
    ["0", "-1", "usuario-invalido"]
)
def test_jwt_usuario_invalido(identificador):

    payload = obtener_payload()

    payload["sub"] = identificador

    assert decodificar_token(firmar(payload)) is None


def test_api_rechaza_token_invalido(client):

    respuesta = client.get(
        "/auth/perfil",
        headers={
            "Authorization": "Bearer token-invalido"
        }
    )

    assert respuesta.status_code == 401, respuesta.text


def test_api_rechaza_token_expirado(client, cliente):

    payload = obtener_payload()

    ahora = datetime.now(timezone.utc)

    payload["sub"] = str(cliente["id_usuario"])
    payload["iat"] = ahora - timedelta(minutes=30)
    payload["nbf"] = payload["iat"]
    payload["exp"] = ahora - timedelta(minutes=1)

    token = firmar(payload)

    respuesta = client.get(
        "/auth/perfil",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert respuesta.status_code == 401, respuesta.text


def test_api_acepta_token_valido(client, cliente):

    respuesta = client.get(
        "/auth/perfil",
        headers=cliente["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    assert respuesta.json()["id_usuario"] == (
        cliente["id_usuario"]
    )