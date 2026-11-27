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
def test_listar_reservas_admin(
    client,
    establecimiento_publicado,
    reserva,
    personal,
    request,
    rol,
    esperado
):

    usuario = request.getfixturevalue(rol)

    id_est = establecimiento_publicado["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/reservas/admin",
        headers=usuario["headers"]
    )

    assert respuesta.status_code == esperado, respuesta.text

    if esperado == 200:

        assert any(
            r["id_reserva"] == reserva["id_reserva"]
            for r in respuesta.json()
        )


def test_detalle_reserva_admin(
    client, propietario, establecimiento_publicado, reserva
):

    id_est = establecimiento_publicado["id_establecimiento"]
    id_res = reserva["id_reserva"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/reservas/admin/{id_res}",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    datos = respuesta.json()

    assert datos["id_reserva"] == id_res
    assert "usuario" in datos


def test_resumen_reservas_admin(
    client, propietario, establecimiento_publicado, reserva
):

    id_est = establecimiento_publicado["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/reservas/admin/resumen",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    datos = respuesta.json()

    assert datos["total"] == 1
    assert datos["pendientes"] == 1
    assert datos["confirmadas"] == 0


def test_filtrar_reservas_admin(
    client, propietario, establecimiento_publicado, reserva
):

    id_est = establecimiento_publicado["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/reservas/admin",
        headers=propietario["headers"],
        params={"estado": "Pendiente"}
    )

    assert respuesta.status_code == 200, respuesta.text
    assert len(respuesta.json()) == 1


def test_reservas_admin_otro_establecimiento(
    client,
    establecimiento_publicado,
    reserva,
    cliente2,
    crear_establecimiento
):

    crear_establecimiento(cliente2)

    id_est = establecimiento_publicado["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/reservas/admin",
        headers=cliente2["headers"]
    )

    assert respuesta.status_code == 403, respuesta.text


def test_reservas_admin_sin_token(
    client, establecimiento_publicado
):

    id_est = establecimiento_publicado["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/reservas/admin"
    )

    assert respuesta.status_code == 401, respuesta.text


def test_admin_no_puede_consultar_reserva_de_otro_negocio(
    client, cliente2, crear_establecimiento, reserva
):

    otro = crear_establecimiento(cliente2)

    id_est = otro["id_establecimiento"]
    id_res = reserva["id_reserva"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/reservas/admin/{id_res}",
        headers=cliente2["headers"]
    )

    assert respuesta.status_code == 404, respuesta.text