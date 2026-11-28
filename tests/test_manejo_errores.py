from uuid import UUID

import pytest

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from pydantic import BaseModel, Field

from sqlalchemy.exc import (
    OperationalError,
    IntegrityError,
    TimeoutError
)

from middleware.request_id import RequestIDMiddleware
from middleware.rate_limit import RateLimitMiddleware

from services.error_service import (
    configurar_manejo_errores
)


class DatosPrueba(BaseModel):

    contrasena: str = Field(min_length=20)


@pytest.fixture
def client_errores():

    app = FastAPI(debug=False)

    app.add_middleware(
        RateLimitMiddleware,
        enabled=True
    )

    app.add_middleware(
        RequestIDMiddleware
    )

    configurar_manejo_errores(app)

    @app.get("/")
    def inicio():

        return {"estado": "ok"}

    @app.get("/error-http/{codigo}")
    def error_http(codigo: int):

        raise HTTPException(
            status_code=codigo,
            detail="Mensaje de prueba"
        )

    @app.get("/error-autenticacion")
    def error_autenticacion():

        raise HTTPException(
            status_code=401,
            detail="Token invalido",
            headers={
                "WWW-Authenticate": "Bearer"
            }
        )

    @app.get("/error-interno")
    def error_interno():

        raise RuntimeError(
            "contrasena_bd=SECRETO_PRUEBA"
        )

    @app.get("/error-conexion")
    def error_conexion():

        raise OperationalError(
            "SELECT * FROM usuarios",
            {"password": "SECRETO_PRUEBA"},
            Exception("Error de conexion")
        )

    @app.get("/error-integridad")
    def error_integridad():

        raise IntegrityError(
            "INSERT INTO usuarios",
            {"password": "SECRETO_PRUEBA"},
            Exception("Error de integridad")
        )

    @app.get("/error-timeout")
    def error_timeout():

        raise TimeoutError("Pool agotado")

    @app.post("/validacion")
    def validar(datos: DatosPrueba):

        return {"estado": "ok"}

    @app.post("/auth/login")
    def login():

        return {"estado": "ok"}

    with TestClient(
        app,
        raise_server_exceptions=False
    ) as client:

        yield client


def test_request_id_presente(client_errores):

    respuesta = client_errores.get("/")

    assert respuesta.status_code == 200

    assert "X-Request-ID" in respuesta.headers


def test_request_id_uuid_valido(client_errores):

    respuesta = client_errores.get("/")

    request_id = respuesta.headers["X-Request-ID"]

    assert str(UUID(request_id)) == request_id


def test_request_id_unico(client_errores):

    primera = client_errores.get("/")
    segunda = client_errores.get("/")

    assert primera.headers["X-Request-ID"] != (
        segunda.headers["X-Request-ID"]
    )


def test_request_id_cliente_ignorado(client_errores):

    respuesta = client_errores.get(
        "/",
        headers={
            "X-Request-ID": "identificador-falso"
        }
    )

    assert respuesta.headers["X-Request-ID"] != (
        "identificador-falso"
    )


@pytest.mark.parametrize(
    "codigo",
    [400, 401, 403, 404, 409]
)
def test_conservar_errores_http(
    client_errores,
    codigo
):

    respuesta = client_errores.get(
        f"/error-http/{codigo}"
    )

    assert respuesta.status_code == codigo

    assert respuesta.json()["detail"] == (
        "Mensaje de prueba"
    )

    assert "X-Request-ID" in respuesta.headers


def test_conservar_cabecera_autenticacion(
    client_errores
):

    respuesta = client_errores.get(
        "/error-autenticacion"
    )

    assert respuesta.status_code == 401

    assert respuesta.headers[
        "WWW-Authenticate"
    ] == "Bearer"


def test_error_500_generico(client_errores):

    respuesta = client_errores.get(
        "/error-interno"
    )

    assert respuesta.status_code == 500

    assert respuesta.json() == {
        "detail": "Error interno del servidor"
    }


def test_error_no_expone_secretos(client_errores):

    respuesta = client_errores.get(
        "/error-interno"
    )

    assert respuesta.status_code == 500

    assert "SECRETO_PRUEBA" not in respuesta.text

    assert "Traceback" not in respuesta.text


def test_error_500_request_id(client_errores):

    respuesta = client_errores.get(
        "/error-interno"
    )

    assert respuesta.status_code == 500

    assert "X-Request-ID" in respuesta.headers


def test_error_conexion_base_datos(client_errores):

    respuesta = client_errores.get(
        "/error-conexion"
    )

    assert respuesta.status_code == 503

    assert respuesta.json()["detail"] == (
        "Servicio temporalmente no disponible"
    )

    assert "SELECT" not in respuesta.text

    assert "SECRETO_PRUEBA" not in respuesta.text


def test_error_integridad_no_expone_sql(
    client_errores
):

    respuesta = client_errores.get(
        "/error-integridad"
    )

    assert respuesta.status_code == 500

    assert "INSERT" not in respuesta.text

    assert "SECRETO_PRUEBA" not in respuesta.text


def test_error_timeout_base_datos(client_errores):

    respuesta = client_errores.get(
        "/error-timeout"
    )

    assert respuesta.status_code == 503


def test_validacion_no_expone_contrasena(
    client_errores
):

    respuesta = client_errores.post(
        "/validacion",
        json={
            "contrasena": "SECRETO_PRUEBA"
        }
    )

    assert respuesta.status_code == 422

    assert "SECRETO_PRUEBA" not in respuesta.text

    errores = respuesta.json()["detail"]

    for error in errores:

        assert "input" not in error
        assert "ctx" not in error


def test_validacion_conserva_ubicacion(
    client_errores
):

    respuesta = client_errores.post(
        "/validacion",
        json={}
    )

    assert respuesta.status_code == 422

    errores = respuesta.json()["detail"]

    assert errores[0]["loc"] == [
        "body",
        "contrasena"
    ]


def test_rate_limit_con_request_id(client_errores):

    for _ in range(10):

        respuesta = client_errores.post(
            "/auth/login"
        )

        assert respuesta.status_code == 200

    respuesta = client_errores.post(
        "/auth/login"
    )

    assert respuesta.status_code == 429

    assert "X-Request-ID" in respuesta.headers

    assert "Retry-After" in respuesta.headers


def test_error_registrado_sin_secretos(
    client_errores,
    caplog
):

    with caplog.at_level(
        "ERROR",
        logger="turtly.errores"
    ):

        respuesta = client_errores.get(
            "/error-interno"
        )

    registros = "\n".join(
        r.getMessage()
        for r in caplog.records
        if r.name == "turtly.errores"
    )

    assert respuesta.headers["X-Request-ID"] in (
        registros
    )

    assert "RuntimeError" in registros

    assert "SECRETO_PRUEBA" not in registros