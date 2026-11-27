def test_crear_establecimiento(establecimiento):

    assert establecimiento["id_establecimiento"] > 0
    assert establecimiento["activo"] is True
    assert establecimiento["publicado"] is False


def test_crear_establecimiento_sin_token(client, categoria):

    respuesta = client.post(
        "/establecimientos",
        json={
            "id_categoria": categoria,
            "nombre": "Establecimiento sin autorizacion",
            "ciudad": "Temuco"
        }
    )

    assert respuesta.status_code == 401, respuesta.text


def test_propietario_asignado(
    client,
    propietario,
    establecimiento
):

    respuesta = client.get(
        "/auth/mis-establecimientos",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    membresias = respuesta.json()

    assert any(
        m["rol"] == "propietario"
        and m["establecimiento"]["id_establecimiento"]
        == establecimiento["id_establecimiento"]
        for m in membresias
    )


def test_configuracion_automatica(
    client,
    propietario,
    establecimiento
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/configuracion",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    assert respuesta.json()["id_establecimiento"] == id_est


def test_establecimiento_no_publicado(
    client,
    establecimiento
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}"
    )

    assert respuesta.status_code == 404, respuesta.text


def test_actualizar_establecimiento(
    client,
    propietario,
    establecimiento
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}",
        headers=propietario["headers"],
        json={
            "nombre": "Establecimiento actualizado"
        }
    )

    assert respuesta.status_code == 200, respuesta.text

    assert respuesta.json()["nombre"] == (
        "Establecimiento actualizado"
    )


def test_requisitos_publicacion_incompletos(
    client,
    propietario,
    establecimiento
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/requisitos-publicacion",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    assert respuesta.json()["puede_publicar"] is False