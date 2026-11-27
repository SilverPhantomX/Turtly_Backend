import pytest


@pytest.mark.parametrize(
    "rol, esperado",
    [
        ("propietario", 200),
        ("administrador", 200),
        ("trabajador", 200),
        ("cliente", 403)
    ]
)
def test_consultar_establecimiento_admin(
    client,
    establecimiento,
    personal,
    request,
    rol,
    esperado
):

    usuario = request.getfixturevalue(rol)

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/admin",
        headers=usuario["headers"]
    )

    assert respuesta.status_code == esperado, respuesta.text


@pytest.mark.parametrize(
    "rol, esperado",
    [
        ("propietario", 200),
        ("administrador", 200),
        ("trabajador", 403),
        ("cliente", 403)
    ]
)
def test_modificar_configuracion(
    client,
    establecimiento,
    personal,
    request,
    rol,
    esperado
):

    usuario = request.getfixturevalue(rol)

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/configuracion",
        headers=usuario["headers"],
        json={
            "confirmacion_automatica": True
        }
    )

    assert respuesta.status_code == esperado, respuesta.text


def test_acceso_sin_autenticacion(
    client,
    establecimiento
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/admin"
    )

    assert respuesta.status_code == 401, respuesta.text


def test_propietario_sin_acceso_a_otro_establecimiento(
    client,
    establecimiento,
    cliente2,
    crear_establecimiento
):

    otro_establecimiento = crear_establecimiento(cliente2)

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/admin",
        headers=cliente2["headers"]
    )

    assert otro_establecimiento["id_establecimiento"] != id_est

    assert respuesta.status_code == 403, respuesta.text