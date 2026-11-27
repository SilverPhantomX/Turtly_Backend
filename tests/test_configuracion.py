def test_actualizar_configuracion(
    client,
    propietario,
    establecimiento
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/configuracion",
        headers=propietario["headers"],
        json={
            "confirmacion_automatica": True,
            "permite_cancelacion": True,
            "anticipacion_minima_minutos": 60,
            "anticipacion_maxima_dias": 15,
            "intervalo_reserva_minutos": 30
        }
    )

    assert respuesta.status_code == 200, respuesta.text

    datos = respuesta.json()

    assert datos["confirmacion_automatica"] is True
    assert datos["anticipacion_minima_minutos"] == 60
    assert datos["anticipacion_maxima_dias"] == 15


def test_anticipacion_invalida(
    client,
    propietario,
    establecimiento
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/configuracion",
        headers=propietario["headers"],
        json={
            "anticipacion_minima_minutos": 2880,
            "anticipacion_maxima_dias": 1
        }
    )

    assert respuesta.status_code == 422, respuesta.text


def test_intervalo_invalido(
    client,
    propietario,
    establecimiento
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/configuracion",
        headers=propietario["headers"],
        json={
            "intervalo_reserva_minutos": 0
        }
    )

    assert respuesta.status_code == 422, respuesta.text


def test_configuracion_persistente(
    client,
    propietario,
    establecimiento
):

    id_est = establecimiento["id_establecimiento"]

    actualizacion = client.patch(
        f"/establecimientos/{id_est}/configuracion",
        headers=propietario["headers"],
        json={
            "requiere_codigo_acceso": True
        }
    )

    assert actualizacion.status_code == 200, actualizacion.text

    consulta = client.get(
        f"/establecimientos/{id_est}/configuracion",
        headers=propietario["headers"]
    )

    assert consulta.status_code == 200, consulta.text
    assert consulta.json()["requiere_codigo_acceso"] is True