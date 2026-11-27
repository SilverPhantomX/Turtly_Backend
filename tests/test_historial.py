def test_historial_cliente(client, cliente, reserva):

    respuesta = client.get(
        "/reservas/mis-reservas",
        headers=cliente["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    assert any(
        r["id_reserva"] == reserva["id_reserva"]
        for r in respuesta.json()
    )


def test_historial_vacio(client, cliente):

    respuesta = client.get(
        "/reservas/mis-reservas",
        headers=cliente["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json() == []


def test_detalle_reserva_propia(client, cliente, reserva):

    id_reserva = reserva["id_reserva"]

    respuesta = client.get(
        f"/reservas/mis-reservas/{id_reserva}",
        headers=cliente["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    datos = respuesta.json()

    assert datos["id_reserva"] == id_reserva
    assert datos["id_usuario"] == cliente["id_usuario"]

    assert "establecimiento" in datos
    assert "recurso" in datos
    assert "servicio" in datos


def test_cliente_no_puede_ver_reserva_ajena(
    client, cliente2, reserva
):

    id_reserva = reserva["id_reserva"]

    respuesta = client.get(
        f"/reservas/mis-reservas/{id_reserva}",
        headers=cliente2["headers"]
    )

    assert respuesta.status_code == 404, respuesta.text


def test_historial_no_incluye_reservas_ajenas(
    client, cliente2, reserva
):

    respuesta = client.get(
        "/reservas/mis-reservas",
        headers=cliente2["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json() == []


def test_historial_filtrar_estado(
    client, cliente, reserva
):

    respuesta = client.get(
        "/reservas/mis-reservas",
        headers=cliente["headers"],
        params={"estado": "Pendiente"}
    )

    assert respuesta.status_code == 200, respuesta.text
    assert len(respuesta.json()) == 1
    assert respuesta.json()[0]["estado"] == "Pendiente"


def test_historial_filtrar_estado_sin_resultados(
    client, cliente, reserva
):

    respuesta = client.get(
        "/reservas/mis-reservas",
        headers=cliente["headers"],
        params={"estado": "Cancelada"}
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json() == []


def test_historial_resumen(client, cliente, reserva):

    respuesta = client.get(
        "/reservas/mis-reservas/resumen",
        headers=cliente["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    datos = respuesta.json()

    assert datos["total"] == 1
    assert datos["pendientes"] == 1
    assert datos["confirmadas"] == 0
    assert datos["canceladas"] == 0
    assert datos["proximas"] == 1


def test_historial_sin_token(client):

    respuesta = client.get(
        "/reservas/mis-reservas"
    )

    assert respuesta.status_code == 401, respuesta.text