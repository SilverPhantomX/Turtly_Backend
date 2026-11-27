def test_crear_asociacion(asociacion, recurso, servicio):

    assert asociacion["id_recurso"] == recurso["id_recurso"]
    assert asociacion["id_servicio"] == servicio["id_servicio"]
    assert asociacion["activo"] is True


def test_listar_asociaciones(
    client, propietario, establecimiento, asociacion
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/asociaciones",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    assert any(
        a["id_recurso"] == asociacion["id_recurso"]
        and a["id_servicio"] == asociacion["id_servicio"]
        for a in respuesta.json()
    )


def test_desactivar_asociacion(
    client, propietario, establecimiento, asociacion
):

    id_est = establecimiento["id_establecimiento"]
    id_rec = asociacion["id_recurso"]
    id_serv = asociacion["id_servicio"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/asociaciones/{id_rec}/{id_serv}/desactivar",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["activo"] is False


def test_reactivar_asociacion(
    client, propietario, establecimiento, asociacion
):

    id_est = establecimiento["id_establecimiento"]
    id_rec = asociacion["id_recurso"]
    id_serv = asociacion["id_servicio"]

    desactivacion = client.patch(
        f"/establecimientos/{id_est}/asociaciones/{id_rec}/{id_serv}/desactivar",
        headers=propietario["headers"]
    )

    assert desactivacion.status_code == 200, desactivacion.text

    respuesta = client.post(
        f"/establecimientos/{id_est}/asociaciones",
        headers=propietario["headers"],
        json={
            "id_recurso": id_rec,
            "id_servicio": id_serv
        }
    )

    assert respuesta.status_code in (200, 201), respuesta.text
    assert respuesta.json()["activo"] is True


def test_asociacion_sin_permisos(
    client, establecimiento, trabajador,
    personal, recurso, servicio
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.post(
        f"/establecimientos/{id_est}/asociaciones",
        headers=trabajador["headers"],
        json={
            "id_recurso": recurso["id_recurso"],
            "id_servicio": servicio["id_servicio"]
        }
    )

    assert respuesta.status_code == 403, respuesta.text