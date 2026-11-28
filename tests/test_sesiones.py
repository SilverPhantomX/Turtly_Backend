from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from models.sesion_model import Sesion
from models.refresh_token_model import RefreshToken

from services.seguridad import (
    hash_refresh_token,
    obtener_identidad_token,
    generar_token
)


@pytest.fixture
def tokens_sesion(client, cliente):

    token = cliente["headers"]["Authorization"].split()[1]

    identidad = obtener_identidad_token(token)

    assert identidad is not None

    # Crear una segunda sesion para obtener
    # ambos tokens directamente del login.

    respuesta = client.post(
        "/auth/login",
        json={
            "correo": cliente["correo"],
            "contrasena": "TurtlyTest2026!"
        }
    )

    assert respuesta.status_code == 200, respuesta.text

    return respuesta.json()


def renovar(client, token):

    return client.post(
        "/auth/refresh",
        json={
            "refresh_token": token
        }
    )


def test_login_entrega_refresh_token(tokens_sesion):

    assert tokens_sesion["access_token"]

    assert tokens_sesion["refresh_token"]

    assert tokens_sesion["token_type"] == "bearer"

    assert tokens_sesion["expires_in"] > 0


def test_login_crea_sesion(db, tokens_sesion, cliente):

    id_usuario, id_sesion = obtener_identidad_token(
        tokens_sesion["access_token"]
    )

    sesion = db.get(Sesion, id_sesion)

    assert sesion is not None

    assert sesion.id_usuario == cliente["id_usuario"]

    assert sesion.fecha_revocacion is None


def test_refresh_almacenado_como_hash(
    db, tokens_sesion
):

    token = tokens_sesion["refresh_token"]

    registro = db.execute(
        select(RefreshToken)
        .where(
            RefreshToken.token_hash
            == hash_refresh_token(token)
        )
    ).scalar_one()

    assert registro.token_hash != token

    assert len(registro.token_hash) == 64

    assert registro.fecha_utilizacion is None


def test_renovar_sesion(client, tokens_sesion):

    respuesta = renovar(
        client,
        tokens_sesion["refresh_token"]
    )

    assert respuesta.status_code == 200, respuesta.text

    datos = respuesta.json()

    assert datos["refresh_token"] != (
        tokens_sesion["refresh_token"]
    )

    assert datos["access_token"] != (
        tokens_sesion["access_token"]
    )


def test_renovacion_mantiene_sesion(
    client, tokens_sesion
):

    identidad_anterior = obtener_identidad_token(
        tokens_sesion["access_token"]
    )

    respuesta = renovar(
        client,
        tokens_sesion["refresh_token"]
    )

    assert respuesta.status_code == 200, respuesta.text

    identidad_nueva = obtener_identidad_token(
        respuesta.json()["access_token"]
    )

    assert identidad_anterior == identidad_nueva


def test_refresh_anterior_marcado_como_utilizado(
    client, db, tokens_sesion
):

    token = tokens_sesion["refresh_token"]

    respuesta = renovar(client, token)

    assert respuesta.status_code == 200, respuesta.text

    registro = db.execute(
        select(RefreshToken)
        .where(
            RefreshToken.token_hash
            == hash_refresh_token(token)
        )
        .execution_options(populate_existing=True)
    ).scalar_one()

    assert registro.fecha_utilizacion is not None


def test_reutilizacion_revoca_sesion(
    client, db, tokens_sesion
):

    token = tokens_sesion["refresh_token"]

    primera = renovar(client, token)

    assert primera.status_code == 200, primera.text

    segunda = renovar(client, token)

    assert segunda.status_code == 401, segunda.text

    _, id_sesion = obtener_identidad_token(
        tokens_sesion["access_token"]
    )

    sesion = db.get(
        Sesion,
        id_sesion,
        populate_existing=True
    )

    assert sesion.fecha_revocacion is not None


def test_nuevo_refresh_invalido_tras_reutilizacion(
    client, tokens_sesion
):

    anterior = tokens_sesion["refresh_token"]

    primera = renovar(client, anterior)

    assert primera.status_code == 200, primera.text

    nuevo = primera.json()["refresh_token"]

    reutilizacion = renovar(client, anterior)

    assert reutilizacion.status_code == 401

    respuesta = renovar(client, nuevo)

    assert respuesta.status_code == 401, respuesta.text


def test_access_token_revocado(
    client, tokens_sesion
):

    anterior = tokens_sesion["refresh_token"]

    primera = renovar(client, anterior)

    assert primera.status_code == 200, primera.text

    reutilizacion = renovar(client, anterior)

    assert reutilizacion.status_code == 401

    for token in (
        tokens_sesion["access_token"],
        primera.json()["access_token"]
    ):

        respuesta = client.get(
            "/auth/perfil",
            headers={
                "Authorization": f"Bearer {token}"
            }
        )

        assert respuesta.status_code == 401, respuesta.text


def test_refresh_token_inexistente(client):

    respuesta = renovar(client, "x" * 64)

    assert respuesta.status_code == 401, respuesta.text


def test_refresh_token_expirado(
    client, db, tokens_sesion
):

    registro = db.execute(
        select(RefreshToken)
        .where(
            RefreshToken.token_hash
            == hash_refresh_token(
                tokens_sesion["refresh_token"]
            )
        )
    ).scalar_one()

    ahora = datetime.now(timezone.utc)

    registro.fecha_creacion = (
        ahora - timedelta(days=2)
    )

    registro.fecha_expiracion = (
        ahora - timedelta(days=1)
    )

    db.commit()

    respuesta = renovar(
        client,
        tokens_sesion["refresh_token"]
    )

    assert respuesta.status_code == 401, respuesta.text


def test_refresh_no_extiende_expiracion(
    client, db, tokens_sesion
):

    _, id_sesion = obtener_identidad_token(
        tokens_sesion["access_token"]
    )

    sesion = db.get(Sesion, id_sesion)

    expiracion_original = sesion.fecha_expiracion

    respuesta = renovar(
        client,
        tokens_sesion["refresh_token"]
    )

    assert respuesta.status_code == 200, respuesta.text

    db.refresh(sesion)

    assert sesion.fecha_expiracion == expiracion_original


def test_access_token_sin_sesion_rechazado(
    client, cliente
):

    token = generar_token(
        cliente["id_usuario"]
    )

    respuesta = client.get(
        "/auth/perfil",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert respuesta.status_code == 401, respuesta.text


def test_refresh_no_revoca_otros_dispositivos(
    client, cliente, tokens_sesion
):

    anterior = tokens_sesion["refresh_token"]

    primera = renovar(client, anterior)

    assert primera.status_code == 200, primera.text

    reutilizacion = renovar(client, anterior)

    assert reutilizacion.status_code == 401

    # El token de la primera sesion debe seguir activo.

    respuesta = client.get(
        "/auth/perfil",
        headers=cliente["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text