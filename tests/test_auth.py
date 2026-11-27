from uuid import uuid4


def datos_usuario():

    return {
        "nombre": "Usuario de prueba",
        "correo": f"test-{uuid4().hex}@example.com",
        "contrasena": "TurtlyTest2026!"
    }


def test_registro_usuario(client):

    datos = datos_usuario()

    respuesta = client.post(
        "/auth/registro",
        json=datos
    )

    assert respuesta.status_code == 201

    usuario = respuesta.json()

    assert usuario["nombre"] == datos["nombre"]
    assert usuario["correo"] == datos["correo"]
    assert usuario["activo"] is True

    assert "contrasena" not in usuario
    assert "contrasena_hash" not in usuario


def test_registro_correo_duplicado(client):

    datos = datos_usuario()

    primera = client.post(
        "/auth/registro",
        json=datos
    )

    segunda = client.post(
        "/auth/registro",
        json=datos
    )

    assert primera.status_code == 201
    assert segunda.status_code == 409


def test_registro_correo_invalido(client):

    datos = datos_usuario()
    datos["correo"] = "correo_invalido"

    respuesta = client.post(
        "/auth/registro",
        json=datos
    )

    assert respuesta.status_code == 422


def test_registro_contrasena_corta(client):

    datos = datos_usuario()
    datos["contrasena"] = "123"

    respuesta = client.post(
        "/auth/registro",
        json=datos
    )

    assert respuesta.status_code == 422


def test_login_correcto(client):

    datos = datos_usuario()

    registro = client.post(
        "/auth/registro",
        json=datos
    )

    assert registro.status_code == 201

    respuesta = client.post(
        "/auth/login",
        json={
            "correo": datos["correo"],
            "contrasena": datos["contrasena"]
        }
    )

    assert respuesta.status_code == 200
    assert "access_token" in respuesta.json()
    assert respuesta.json()["token_type"] == "bearer"


def test_login_incorrecto(client):

    datos = datos_usuario()

    registro = client.post(
        "/auth/registro",
        json=datos
    )

    assert registro.status_code == 201

    respuesta = client.post(
        "/auth/login",
        json={
            "correo": datos["correo"],
            "contrasena": "incorrecta"
        }
    )

    assert respuesta.status_code == 401


def test_perfil_autenticado(client):

    datos = datos_usuario()

    registro = client.post(
        "/auth/registro",
        json=datos
    )

    assert registro.status_code == 201

    login = client.post(
        "/auth/login",
        json={
            "correo": datos["correo"],
            "contrasena": datos["contrasena"]
        }
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    respuesta = client.get(
        "/auth/perfil",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert respuesta.status_code == 200

    assert respuesta.json()["correo"] == datos["correo"]


def test_perfil_sin_token(client):

    respuesta = client.get("/auth/perfil")

    assert respuesta.status_code == 401


def test_token_invalido(client):

    respuesta = client.get(
        "/auth/perfil",
        headers={
            "Authorization": "Bearer token_invalido"
        }
    )

    assert respuesta.status_code == 401