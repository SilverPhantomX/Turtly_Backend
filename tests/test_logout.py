import pytest

from uuid import uuid4
from datetime import datetime, timedelta, timezone

from models.sesion_model import Sesion

from services.seguridad import (
    obtener_identidad_token
)


def headers_token(token):

    return {
        "Authorization": f"Bearer {token}"
    }


def iniciar_sesion(client, usuario):

    respuesta = client.post(
        "/auth/login",
        json={
            "correo": usuario["correo"],
            "contrasena": "TurtlyTest2026!"
        }
    )

    assert respuesta.status_code == 200, respuesta.text

    return respuesta.json()


def consultar_perfil(client, token):

    return client.get(
        "/auth/perfil",
        headers=headers_token(token)
    )


def renovar(client, token):

    return client.post(
        "/auth/refresh",
        json={
            "refresh_token": token
        }
    )


@pytest.fixture
def segunda_sesion(client, cliente):

    return iniciar_sesion(client, cliente)


def test_listar_sesiones(
    client, cliente, segunda_sesion
):

    respuesta = client.get(
        "/auth/sesiones",
        headers=cliente["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    assert len(respuesta.json()) == 2


def test_identificar_sesion_actual(
    client, cliente, segunda_sesion
):

    token = cliente["headers"]["Authorization"].split()[1]

    _, id_actual = obtener_identidad_token(token)

    respuesta = client.get(
        "/auth/sesiones",
        headers=cliente["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    actuales = [
        s for s in respuesta.json()
        if s["es_actual"]
    ]

    assert len(actuales) == 1

    assert actuales[0]["id_sesion"] == str(id_actual)


def test_sesiones_no_exponen_secretos(
    client, cliente
):

    respuesta = client.get(
        "/auth/sesiones",
        headers=cliente["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    for sesion in respuesta.json():

        assert "token_hash" not in sesion
        assert "refresh_token" not in sesion
        assert "access_token" not in sesion


def test_logout(
    client, cliente
):

    respuesta = client.post(
        "/auth/logout",
        headers=cliente["headers"]
    )

    assert respuesta.status_code == 204, respuesta.text

    assert respuesta.content == b""


def test_logout_invalida_access_token(
    client, cliente, segunda_sesion
):

    token = segunda_sesion["access_token"]

    respuesta = client.post(
        "/auth/logout",
        headers=headers_token(token)
    )

    assert respuesta.status_code == 204, respuesta.text

    perfil = consultar_perfil(client, token)

    assert perfil.status_code == 401, perfil.text


def test_logout_invalida_refresh_token(
    client, segunda_sesion
):

    respuesta = client.post(
        "/auth/logout",
        headers=headers_token(
            segunda_sesion["access_token"]
        )
    )

    assert respuesta.status_code == 204, respuesta.text

    renovacion = renovar(
        client,
        segunda_sesion["refresh_token"]
    )

    assert renovacion.status_code == 401, renovacion.text


def test_logout_conserva_otras_sesiones(
    client, cliente, segunda_sesion
):

    respuesta = client.post(
        "/auth/logout",
        headers=cliente["headers"]
    )

    assert respuesta.status_code == 204, respuesta.text

    perfil = consultar_perfil(
        client,
        segunda_sesion["access_token"]
    )

    assert perfil.status_code == 200, perfil.text


def test_logout_registra_revocacion(
    client, db, cliente
):

    token = cliente["headers"]["Authorization"].split()[1]

    _, id_sesion = obtener_identidad_token(token)

    respuesta = client.post(
        "/auth/logout",
        headers=cliente["headers"]
    )

    assert respuesta.status_code == 204, respuesta.text

    registro = db.get(
        Sesion,
        id_sesion,
        populate_existing=True
    )

    assert registro is not None
    assert registro.fecha_revocacion is not None


def test_logout_all(
    client, cliente, segunda_sesion
):

    respuesta = client.post(
        "/auth/logout-all",
        headers=cliente["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    assert respuesta.json()["sesiones_revocadas"] == 2

    consulta = client.get(
        "/auth/perfil",
        headers=cliente["headers"]
    )

    assert consulta.status_code == 401

    perfil = consultar_perfil(
        client,
        segunda_sesion["access_token"]
    )

    assert perfil.status_code == 401

    renovacion = renovar(
        client,
        segunda_sesion["refresh_token"]
    )

    assert renovacion.status_code == 401


def test_logout_all_no_afecta_otros_usuarios(
    client, cliente, cliente2
):

    respuesta = client.post(
        "/auth/logout-all",
        headers=cliente["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    perfil = client.get(
        "/auth/perfil",
        headers=cliente2["headers"]
    )

    assert perfil.status_code == 200, perfil.text


def test_revocar_sesion_especifica(
    client, cliente, segunda_sesion
):

    _, id_sesion = obtener_identidad_token(
        segunda_sesion["access_token"]
    )

    respuesta = client.delete(
        f"/auth/sesiones/{id_sesion}",
        headers=cliente["headers"]
    )

    assert respuesta.status_code == 204, respuesta.text

    perfil = consultar_perfil(
        client,
        segunda_sesion["access_token"]
    )

    assert perfil.status_code == 401

    actual = client.get(
        "/auth/perfil",
        headers=cliente["headers"]
    )

    assert actual.status_code == 200


def test_no_revocar_sesion_ajena(
    client, cliente, cliente2
):

    token = cliente2["headers"]["Authorization"].split()[1]

    _, id_sesion = obtener_identidad_token(token)

    respuesta = client.delete(
        f"/auth/sesiones/{id_sesion}",
        headers=cliente["headers"]
    )

    assert respuesta.status_code == 404, respuesta.text

    perfil = consultar_perfil(client, token)

    assert perfil.status_code == 200


def test_revocar_sesion_inexistente(
    client, cliente
):

    respuesta = client.delete(
        f"/auth/sesiones/{uuid4()}",
        headers=cliente["headers"]
    )

    assert respuesta.status_code == 404, respuesta.text


def test_sesiones_revocadas_no_aparecen(
    client, cliente, segunda_sesion
):

    _, id_sesion = obtener_identidad_token(
        segunda_sesion["access_token"]
    )

    revocacion = client.delete(
        f"/auth/sesiones/{id_sesion}",
        headers=cliente["headers"]
    )

    assert revocacion.status_code == 204

    respuesta = client.get(
        "/auth/sesiones",
        headers=cliente["headers"]
    )

    assert respuesta.status_code == 200

    sesiones = respuesta.json()

    assert len(sesiones) == 1

    assert sesiones[0]["es_actual"] is True


def test_sesion_expirada_rechaza_tokens(
    client, db, segunda_sesion
):

    token = segunda_sesion["access_token"]

    _, id_sesion = obtener_identidad_token(token)

    registro = db.get(Sesion, id_sesion)

    ahora = datetime.now(timezone.utc)

    registro.fecha_creacion = ahora - timedelta(days=31)
    registro.fecha_expiracion = ahora - timedelta(days=1)

    db.commit()

    perfil = consultar_perfil(client, token)

    assert perfil.status_code == 401

    renovacion = renovar(
        client,
        segunda_sesion["refresh_token"]
    )

    assert renovacion.status_code == 401


def test_logout_sin_autenticacion(client):

    respuesta = client.post("/auth/logout")

    assert respuesta.status_code == 401, respuesta.text