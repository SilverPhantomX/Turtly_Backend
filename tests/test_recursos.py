def test_crear_recurso(recurso):

    assert recurso["id_recurso"] > 0
    assert recurso["capacidad"] == 4
    assert recurso["activo"] is True


def test_listar_recursos(
    client, propietario, establecimiento, recurso
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/recursos",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    assert any(
        r["id_recurso"] == recurso["id_recurso"]
        for r in respuesta.json()
    )


def test_actualizar_recurso(
    client, propietario, establecimiento, recurso
):

    id_est = establecimiento["id_establecimiento"]
    id_rec = recurso["id_recurso"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/recursos/{id_rec}",
        headers=propietario["headers"],
        json={
            "nombre": "Sala actualizada",
            "capacidad": 10
        }
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["capacidad"] == 10
    assert respuesta.json()["nombre"] == "Sala actualizada"


def test_capacidad_invalida(
    client, propietario, establecimiento
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.post(
        f"/establecimientos/{id_est}/recursos",
        headers=propietario["headers"],
        json={
            "nombre": "Sala invalida",
            "tipo": "Sala",
            "capacidad": 0
        }
    )

    assert respuesta.status_code == 422, respuesta.text


def test_desactivar_recurso(
    client, propietario, establecimiento, recurso
):

    id_est = establecimiento["id_establecimiento"]
    id_rec = recurso["id_recurso"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/recursos/{id_rec}/desactivar",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["activo"] is False

    listado = client.get(
        f"/establecimientos/{id_est}/recursos",
        headers=propietario["headers"]
    )

    assert listado.status_code == 200, listado.text

    assert not any(
        r["id_recurso"] == id_rec
        for r in listado.json()
    )


def test_reactivar_recurso(
    client, propietario, establecimiento, recurso
):

    id_est = establecimiento["id_establecimiento"]
    id_rec = recurso["id_recurso"]

    ruta = f"/establecimientos/{id_est}/recursos/{id_rec}"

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


def test_trabajador_no_puede_crear_recurso(
    client, establecimiento, trabajador, personal
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.post(
        f"/establecimientos/{id_est}/recursos",
        headers=trabajador["headers"],
        json={
            "nombre": "Sala sin permiso",
            "tipo": "Sala",
            "capacidad": 4
        }
    )

    assert respuesta.status_code == 403, respuesta.text