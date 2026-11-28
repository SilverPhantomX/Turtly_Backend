from uuid import UUID

import pytest

from sqlalchemy import select, func

from models.auditoria_model import EventoAuditoria

from services.seguridad import obtener_identidad_token

from tests.test_logout import (
    iniciar_sesion,
    headers_token
)


@pytest.fixture
def tokens_auditoria(client, cliente):

    return iniciar_sesion(client, cliente)


def obtener_evento(db, accion, id_entidad):

    return db.scalar(
        select(EventoAuditoria)
        .where(
            EventoAuditoria.accion == accion,
            EventoAuditoria.id_entidad == str(id_entidad)
        )
        .order_by(
            EventoAuditoria.fecha_evento.desc()
        )
        .limit(1)
    )


def contar_eventos_sesion(db, id_sesion):

    return db.scalar(
        select(func.count())
        .select_from(EventoAuditoria)
        .where(
            EventoAuditoria.entidad == "sesion",
            EventoAuditoria.id_entidad == str(id_sesion)
        )
    )


def test_auditoria_login(
    db, cliente, tokens_auditoria
):

    _, id_sesion = obtener_identidad_token(
        tokens_auditoria["access_token"]
    )

    evento = obtener_evento(
        db, "auth.login", id_sesion
    )

    assert evento is not None

    assert evento.id_usuario == cliente["id_usuario"]

    assert evento.entidad == "sesion"

    assert evento.id_establecimiento is None


def test_auditoria_login_request_id(
    client, db, cliente
):

    respuesta = client.post(
        "/auth/login",
        json={
            "correo": cliente["correo"],
            "contrasena": "TurtlyTest2026!"
        }
    )

    assert respuesta.status_code == 200

    _, id_sesion = obtener_identidad_token(
        respuesta.json()["access_token"]
    )

    evento = obtener_evento(
        db, "auth.login", id_sesion
    )

    assert evento is not None

    assert isinstance(evento.request_id, UUID)

    assert str(evento.request_id) == (
        respuesta.headers["X-Request-ID"]
    )


def test_auditoria_login_fallido(
    client, db, cliente
):

    def contar():

        return db.scalar(
            select(func.count())
            .select_from(EventoAuditoria)
            .where(
                EventoAuditoria.accion == "auth.login",
                EventoAuditoria.id_usuario ==
                cliente["id_usuario"]
            )
        )

    antes = contar()

    respuesta = client.post(
        "/auth/login",
        json={
            "correo": cliente["correo"],
            "contrasena": "ContrasenaIncorrecta123"
        }
    )

    assert respuesta.status_code == 401

    assert contar() == antes


def test_auditoria_logout(
    client, db, cliente, tokens_auditoria
):

    token = tokens_auditoria["access_token"]

    _, id_sesion = obtener_identidad_token(token)

    respuesta = client.post(
        "/auth/logout",
        headers=headers_token(token)
    )

    assert respuesta.status_code == 204

    evento = obtener_evento(
        db, "auth.logout", id_sesion
    )

    assert evento is not None

    assert evento.id_usuario == cliente["id_usuario"]


def test_auditoria_revocar_otro_dispositivo(
    client, db, cliente, tokens_auditoria
):

    _, id_sesion = obtener_identidad_token(
        tokens_auditoria["access_token"]
    )

    respuesta = client.delete(
        f"/auth/sesiones/{id_sesion}",
        headers=cliente["headers"]
    )

    assert respuesta.status_code == 204

    evento = obtener_evento(
        db, "auth.sesion_revocada", id_sesion
    )

    assert evento is not None

    assert evento.id_usuario == cliente["id_usuario"]


def test_auditoria_logout_all(
    client, db, cliente, tokens_auditoria
):

    respuesta = client.post(
        "/auth/logout-all",
        headers=cliente["headers"]
    )

    assert respuesta.status_code == 200

    evento = obtener_evento(
        db,
        "auth.logout_all",
        cliente["id_usuario"]
    )

    assert evento is not None

    assert evento.id_usuario == cliente["id_usuario"]

    assert evento.detalles["sesiones_revocadas"] == 2


def test_auditoria_refresh_normal(
    client, db, tokens_auditoria
):

    _, id_sesion = obtener_identidad_token(
        tokens_auditoria["access_token"]
    )

    antes = contar_eventos_sesion(
        db, id_sesion
    )

    respuesta = client.post(
        "/auth/refresh",
        json={
            "refresh_token":
                tokens_auditoria["refresh_token"]
        }
    )

    assert respuesta.status_code == 200

    assert contar_eventos_sesion(
        db, id_sesion
    ) == antes


def test_auditoria_token_reutilizado(
    client, db, tokens_auditoria
):

    _, id_sesion = obtener_identidad_token(
        tokens_auditoria["access_token"]
    )

    datos = {
        "refresh_token":
            tokens_auditoria["refresh_token"]
    }

    primera = client.post(
        "/auth/refresh",
        json=datos
    )

    assert primera.status_code == 200

    segunda = client.post(
        "/auth/refresh",
        json=datos
    )

    assert segunda.status_code == 401

    evento = obtener_evento(
        db, "auth.token_reutilizado", id_sesion
    )

    assert evento is not None

    assert evento.id_usuario is None

    assert str(evento.request_id) == (
        segunda.headers["X-Request-ID"]
    )


def test_auditoria_revocacion_no_autorizada(
    client, db, cliente2, tokens_auditoria
):

    _, id_sesion = obtener_identidad_token(
        tokens_auditoria["access_token"]
    )

    antes = contar_eventos_sesion(
        db, id_sesion
    )

    respuesta = client.delete(
        f"/auth/sesiones/{id_sesion}",
        headers=cliente2["headers"]
    )

    assert respuesta.status_code == 404

    assert contar_eventos_sesion(
        db, id_sesion
    ) == antes


def test_auditoria_sesion_no_almacena_tokens(
    db, tokens_auditoria
):

    _, id_sesion = obtener_identidad_token(
        tokens_auditoria["access_token"]
    )

    evento = obtener_evento(
        db, "auth.login", id_sesion
    )

    assert evento is not None

    contenido = str(evento.detalles)

    assert tokens_auditoria["access_token"] not in contenido

    assert tokens_auditoria["refresh_token"] not in contenido

    assert evento.detalles == {}