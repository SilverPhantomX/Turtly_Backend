import pytest

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.conexion import engine

from models.sesion_model import Sesion
from models.refresh_token_model import RefreshToken

from services.seguridad import obtener_identidad_token

from tests.concurrencia_helper import (
    EscenarioConcurrencia,
    ejecutar_simultaneamente
)


pytestmark = pytest.mark.concurrencia


@pytest.fixture
def escenario_sesiones():

    escenario = EscenarioConcurrencia()

    try:

        escenario.preparar()

        yield escenario

    finally:

        escenario.limpiar()


def iniciar_sesion(escenario):

    respuesta = escenario.client.post(
        "/auth/login",
        json={
            "correo": escenario.cliente1["correo"],
            "contrasena": "TurtlyTest2026!"
        }
    )

    assert respuesta.status_code == 200, respuesta.text

    return respuesta.json()


def solicitud_refresh(token):

    return (
        "POST",
        "/auth/refresh",
        {
            "json": {
                "refresh_token": token
            }
        }
    )


def solicitud_logout(token):

    return (
        "POST",
        "/auth/logout",
        {
            "headers": {
                "Authorization": f"Bearer {token}"
            }
        }
    )


def comprobar_sesion_revocada(tokens):

    _, id_sesion = obtener_identidad_token(
        tokens["access_token"]
    )

    with Session(engine) as db:

        registro = db.get(Sesion, id_sesion)

        assert registro is not None
        assert registro.fecha_revocacion is not None


def test_refresh_simultaneo_mismo_token(
    escenario_sesiones
):

    e = escenario_sesiones

    tokens = iniciar_sesion(e)

    refresh = tokens["refresh_token"]

    respuestas = ejecutar_simultaneamente(
        solicitud_refresh(refresh),
        solicitud_refresh(refresh)
    )

    codigos = sorted(
        r.status_code for r in respuestas
    )

    assert codigos == [200, 401], [
        r.text for r in respuestas
    ]

    comprobar_sesion_revocada(tokens)

    nueva = next(
        r.json()
        for r in respuestas
        if r.status_code == 200
    )

    respuesta = e.client.post(
        "/auth/refresh",
        json={
            "refresh_token": nueva["refresh_token"]
        }
    )

    assert respuesta.status_code == 401

    perfil = e.client.get(
        "/auth/perfil",
        headers={
            "Authorization":
                f"Bearer {nueva['access_token']}"
        }
    )

    assert perfil.status_code == 401

    _, id_sesion = obtener_identidad_token(
        tokens["access_token"]
    )

    with Session(engine) as db:

        registros = db.execute(
            select(RefreshToken)
            .where(
                RefreshToken.id_sesion == id_sesion
            )
        ).scalars().all()

        assert len(registros) == 2

        sin_utilizar = [
            r for r in registros
            if r.fecha_utilizacion is None
        ]

        assert len(sin_utilizar) == 1


def test_refresh_y_logout_simultaneos(
    escenario_sesiones
):

    e = escenario_sesiones

    tokens = iniciar_sesion(e)

    renovacion, logout = ejecutar_simultaneamente(
        solicitud_refresh(
            tokens["refresh_token"]
        ),
        solicitud_logout(
            tokens["access_token"]
        )
    )

    assert logout.status_code == 204, logout.text

    assert renovacion.status_code in (
        200, 401
    ), renovacion.text

    comprobar_sesion_revocada(tokens)

    if renovacion.status_code == 200:

        refresh = renovacion.json()["refresh_token"]

        respuesta = e.client.post(
            "/auth/refresh",
            json={
                "refresh_token": refresh
            }
        )

        assert respuesta.status_code == 401


def test_refresh_simultaneo_distintas_sesiones(
    escenario_sesiones
):

    e = escenario_sesiones

    primera = iniciar_sesion(e)
    segunda = iniciar_sesion(e)

    respuestas = ejecutar_simultaneamente(
        solicitud_refresh(
            primera["refresh_token"]
        ),
        solicitud_refresh(
            segunda["refresh_token"]
        )
    )

    assert all(
        r.status_code == 200
        for r in respuestas
    ), [r.text for r in respuestas]

    identidades = []

    for respuesta in respuestas:

        datos = respuesta.json()

        identidad = obtener_identidad_token(
            datos["access_token"]
        )

        assert identidad is not None

        identidades.append(identidad)

        perfil = e.client.get(
            "/auth/perfil",
            headers={
                "Authorization":
                    f"Bearer {datos['access_token']}"
            }
        )

        assert perfil.status_code == 200

    assert identidades[0][0] == identidades[1][0]
    assert identidades[0][1] != identidades[1][1]