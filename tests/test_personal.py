import pytest


def test_listar_personal(
    client, propietario, establecimiento, personal
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/personal",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    roles = {
        p["rol"] for p in respuesta.json()
    }

    assert roles == {
        "propietario",
        "administrador",
        "trabajador"
    }


def test_incorporar_trabajador(
    client, propietario, establecimiento, cliente
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.post(
        f"/establecimientos/{id_est}/personal",
        headers=propietario["headers"],
        json={
            "correo": cliente["correo"],
            "rol": "trabajador"
        }
    )

    assert respuesta.status_code == 201, respuesta.text
    assert respuesta.json()["rol"] == "trabajador"
    assert respuesta.json()["id_usuario"] == cliente["id_usuario"]


def test_incorporar_usuario_duplicado(
    client, propietario, establecimiento, personal, trabajador
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.post(
        f"/establecimientos/{id_est}/personal",
        headers=propietario["headers"],
        json={
            "correo": trabajador["correo"],
            "rol": "trabajador"
        }
    )

    assert respuesta.status_code == 409, respuesta.text


def test_incorporar_usuario_inexistente(
    client, propietario, establecimiento
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.post(
        f"/establecimientos/{id_est}/personal",
        headers=propietario["headers"],
        json={
            "correo": "usuario-inexistente@example.com",
            "rol": "trabajador"
        }
    )

    assert respuesta.status_code == 404, respuesta.text


def test_cambiar_rol_trabajador(
    client, propietario, establecimiento, personal
):

    id_est = establecimiento["id_establecimiento"]
    id_mem = personal["trabajador"]["id_membresia"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/personal/{id_mem}/rol",
        headers=propietario["headers"],
        json={
            "rol": "administrador"
        }
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["rol"] == "administrador"


def test_desactivar_trabajador(
    client, propietario, establecimiento, personal, trabajador
):

    id_est = establecimiento["id_establecimiento"]
    id_mem = personal["trabajador"]["id_membresia"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/personal/{id_mem}/desactivar",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["activo"] is False

    consulta = client.get(
        f"/establecimientos/{id_est}/admin",
        headers=trabajador["headers"]
    )

    assert consulta.status_code == 403, consulta.text

    perfil = client.get(
        "/auth/perfil",
        headers=trabajador["headers"]
    )

    assert perfil.status_code == 200, perfil.text
    assert perfil.json()["activo"] is True


def test_reactivar_trabajador(
    client, propietario, establecimiento, personal, trabajador
):

    id_est = establecimiento["id_establecimiento"]
    id_mem = personal["trabajador"]["id_membresia"]

    ruta = f"/establecimientos/{id_est}/personal/{id_mem}"

    desactivacion = client.patch(
        f"{ruta}/desactivar",
        headers=propietario["headers"]
    )

    assert desactivacion.status_code == 200, desactivacion.text

    respuesta = client.patch(
        f"{ruta}/reactivar",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["activo"] is True

    consulta = client.get(
        f"/establecimientos/{id_est}/admin",
        headers=trabajador["headers"]
    )

    assert consulta.status_code == 200, consulta.text


@pytest.mark.parametrize(
    "rol, esperado",
    [
        ("propietario", 201),
        ("administrador", 201),
        ("trabajador", 403),
        ("cliente", 403)
    ]
)
def test_permisos_incorporar_trabajador(
    client, establecimiento, personal,
    crear_usuario, request, rol, esperado
):

    operador = request.getfixturevalue(rol)
    nuevo = crear_usuario("Nuevo trabajador")

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.post(
        f"/establecimientos/{id_est}/personal",
        headers=operador["headers"],
        json={
            "correo": nuevo["correo"],
            "rol": "trabajador"
        }
    )

    assert respuesta.status_code == esperado, respuesta.text


def test_administrador_no_puede_incorporar_administrador(
    client, administrador, establecimiento, personal, cliente
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.post(
        f"/establecimientos/{id_est}/personal",
        headers=administrador["headers"],
        json={
            "correo": cliente["correo"],
            "rol": "administrador"
        }
    )

    assert respuesta.status_code == 403, respuesta.text


def test_administrador_no_puede_cambiar_roles(
    client, administrador, establecimiento, personal
):

    id_est = establecimiento["id_establecimiento"]
    id_mem = personal["trabajador"]["id_membresia"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/personal/{id_mem}/rol",
        headers=administrador["headers"],
        json={
            "rol": "administrador"
        }
    )

    assert respuesta.status_code == 403, respuesta.text


@pytest.mark.parametrize(
    "rol",
    ["propietario", "administrador"]
)
def test_no_desactivar_propietario(
    client, propietario, establecimiento,
    personal, request, rol
):

    operador = request.getfixturevalue(rol)

    id_est = establecimiento["id_establecimiento"]

    listado = client.get(
        f"/establecimientos/{id_est}/personal",
        headers=propietario["headers"]
    )

    assert listado.status_code == 200, listado.text

    membresia = next(
        p for p in listado.json()
        if p["rol"] == "propietario"
    )

    id_mem = membresia["id_membresia"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/personal/{id_mem}/desactivar",
        headers=operador["headers"]
    )

    assert respuesta.status_code == 403, respuesta.text


def test_no_incorporar_nuevo_propietario(
    client, propietario, establecimiento, cliente
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.post(
        f"/establecimientos/{id_est}/personal",
        headers=propietario["headers"],
        json={
            "correo": cliente["correo"],
            "rol": "propietario"
        }
    )

    assert respuesta.status_code == 422, respuesta.text


def test_cliente_no_puede_consultar_personal(
    client, cliente, establecimiento
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/personal",
        headers=cliente["headers"]
    )

    assert respuesta.status_code == 403, respuesta.text


def test_personal_no_expone_contrasenas(
    client, propietario, establecimiento, personal
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/personal",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    for integrante in respuesta.json():

        usuario = integrante["usuario"]

        assert "contrasena" not in usuario
        assert "contrasena_hash" not in usuario