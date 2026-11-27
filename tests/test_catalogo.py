def test_catalogo_servicios(
    client, establecimiento_publicado, servicio
):

    id_est = establecimiento_publicado["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/catalogo/servicios"
    )

    assert respuesta.status_code == 200, respuesta.text

    assert any(
        s["id_servicio"] == servicio["id_servicio"]
        for s in respuesta.json()
    )


def test_catalogo_recursos(
    client, establecimiento_publicado, recurso, servicio
):

    id_est = establecimiento_publicado["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/catalogo/recursos",
        params={
            "id_servicio": servicio["id_servicio"],
            "cantidad_personas": 2
        }
    )

    assert respuesta.status_code == 200, respuesta.text

    assert any(
        r["id_recurso"] == recurso["id_recurso"]
        for r in respuesta.json()
    )


def test_catalogo_capacidad_insuficiente(
    client, establecimiento_publicado, servicio
):

    id_est = establecimiento_publicado["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/catalogo/recursos",
        params={
            "id_servicio": servicio["id_servicio"],
            "cantidad_personas": 5
        }
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json() == []


def test_catalogo_reglas(
    client, establecimiento_publicado
):

    id_est = establecimiento_publicado["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/catalogo/reglas"
    )

    assert respuesta.status_code == 200, respuesta.text

    datos = respuesta.json()

    assert datos["modo_asignacion"] == "manual"
    assert datos["permite_cancelacion"] is True
    assert datos["requiere_codigo_acceso"] is True


def test_catalogo_establecimiento_no_publicado(
    client, establecimiento
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/catalogo/servicios"
    )

    assert respuesta.status_code == 404, respuesta.text


def test_catalogo_asignacion_automatica(
    client, propietario, establecimiento_publicado, servicio
):

    id_est = establecimiento_publicado["id_establecimiento"]

    configuracion = client.patch(
        f"/establecimientos/{id_est}/configuracion",
        headers=propietario["headers"],
        json={
            "modo_asignacion": "automatica"
        }
    )

    assert configuracion.status_code == 200, configuracion.text

    respuesta = client.get(
        f"/establecimientos/{id_est}/catalogo/recursos",
        params={
            "id_servicio": servicio["id_servicio"],
            "cantidad_personas": 2
        }
    )

    assert respuesta.status_code == 422, respuesta.text