from decimal import Decimal


def test_crear_servicio(servicio):

    assert servicio["id_servicio"] > 0
    assert servicio["duracion_minutos"] == 60
    assert Decimal(str(servicio["precio"])) == Decimal("5000")
    assert servicio["activo"] is True


def test_listar_servicios(
    client, propietario, establecimiento, servicio
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/servicios",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    assert any(
        s["id_servicio"] == servicio["id_servicio"]
        for s in respuesta.json()
    )


def test_actualizar_servicio(
    client, propietario, establecimiento, servicio
):

    id_est = establecimiento["id_establecimiento"]
    id_serv = servicio["id_servicio"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/servicios/{id_serv}",
        headers=propietario["headers"],
        json={
            "nombre": "Reserva extendida",
            "duracion_minutos": 90,
            "precio": 8000
        }
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["duracion_minutos"] == 90


def test_duracion_invalida(
    client, propietario, establecimiento
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.post(
        f"/establecimientos/{id_est}/servicios",
        headers=propietario["headers"],
        json={
            "nombre": "Servicio invalido",
            "duracion_minutos": 0,
            "precio": 5000,
            "moneda": "CLP"
        }
    )

    assert respuesta.status_code == 422, respuesta.text


def test_precio_negativo(
    client, propietario, establecimiento
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.post(
        f"/establecimientos/{id_est}/servicios",
        headers=propietario["headers"],
        json={
            "nombre": "Precio invalido",
            "duracion_minutos": 60,
            "precio": -100,
            "moneda": "CLP"
        }
    )

    assert respuesta.status_code == 422, respuesta.text


def test_desactivar_servicio(
    client, propietario, establecimiento, servicio
):

    id_est = establecimiento["id_establecimiento"]
    id_serv = servicio["id_servicio"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/servicios/{id_serv}/desactivar",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["activo"] is False


def test_reactivar_servicio(
    client, propietario, establecimiento, servicio
):

    id_est = establecimiento["id_establecimiento"]
    id_serv = servicio["id_servicio"]

    ruta = f"/establecimientos/{id_est}/servicios/{id_serv}"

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


def test_trabajador_no_puede_crear_servicio(
    client, establecimiento, trabajador, personal
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.post(
        f"/establecimientos/{id_est}/servicios",
        headers=trabajador["headers"],
        json={
            "nombre": "Servicio sin permiso",
            "duracion_minutos": 60,
            "precio": 5000,
            "moneda": "CLP"
        }
    )

    assert respuesta.status_code == 403, respuesta.text