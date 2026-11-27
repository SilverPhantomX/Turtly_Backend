import pytest


def cambiar_estado(
    client, usuario, establecimiento, id_reserva, estado
):

    id_est = establecimiento["id_establecimiento"]

    return client.patch(
        f"/establecimientos/{id_est}/reservas/admin/{id_reserva}/estado",
        headers=usuario["headers"],
        json={
            "estado": estado
        }
    )


def test_confirmar_reserva_pendiente(
    client, propietario, establecimiento_publicado, reserva
):

    respuesta = cambiar_estado(
        client,
        propietario,
        establecimiento_publicado,
        reserva["id_reserva"],
        "Confirmada"
    )

    assert respuesta.status_code == 200, respuesta.text

    datos = respuesta.json()

    assert datos["estado"] == "Confirmada"
    assert datos["fecha_confirmacion"] is not None
    assert datos["codigo_acceso"] is not None


def test_rechazar_reserva_pendiente(
    client, propietario, establecimiento_publicado, reserva
):

    respuesta = cambiar_estado(
        client,
        propietario,
        establecimiento_publicado,
        reserva["id_reserva"],
        "Rechazada"
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["estado"] == "Rechazada"


def test_rechazar_reserva_libera_horario(
    client,
    propietario,
    establecimiento_publicado,
    reserva,
    crear_reserva,
    cliente2
):

    rechazo = cambiar_estado(
        client,
        propietario,
        establecimiento_publicado,
        reserva["id_reserva"],
        "Rechazada"
    )

    assert rechazo.status_code == 200, rechazo.text

    respuesta = crear_reserva(cliente2)

    assert respuesta.status_code == 201, respuesta.text


@pytest.mark.parametrize(
    "estado",
    ["Finalizada", "No asistió"]
)
def test_no_finalizar_reserva_pendiente(
    client,
    propietario,
    establecimiento_publicado,
    reserva,
    estado
):

    respuesta = cambiar_estado(
        client,
        propietario,
        establecimiento_publicado,
        reserva["id_reserva"],
        estado
    )

    assert respuesta.status_code == 409, respuesta.text


@pytest.mark.parametrize(
    "estado",
    ["Finalizada", "No asistió"]
)
def test_no_finalizar_reserva_antes_del_termino(
    client,
    propietario,
    establecimiento_publicado,
    reserva_confirmada,
    estado
):

    respuesta = cambiar_estado(
        client,
        propietario,
        establecimiento_publicado,
        reserva_confirmada["id_reserva"],
        estado
    )

    assert respuesta.status_code == 409, respuesta.text


def test_finalizar_reserva(
    client,
    propietario,
    establecimiento_publicado,
    reserva_finalizada_en_tiempo
):

    respuesta = cambiar_estado(
        client,
        propietario,
        establecimiento_publicado,
        reserva_finalizada_en_tiempo,
        "Finalizada"
    )

    assert respuesta.status_code == 200, respuesta.text

    datos = respuesta.json()

    assert datos["estado"] == "Finalizada"
    assert datos["codigo_acceso"] is None


def test_marcar_no_asistio(
    client,
    propietario,
    establecimiento_publicado,
    reserva_finalizada_en_tiempo
):

    respuesta = cambiar_estado(
        client,
        propietario,
        establecimiento_publicado,
        reserva_finalizada_en_tiempo,
        "No asistió"
    )

    assert respuesta.status_code == 200, respuesta.text

    datos = respuesta.json()

    assert datos["estado"] == "No asistió"
    assert datos["codigo_acceso"] is None


def test_no_confirmar_reserva_rechazada(
    client,
    propietario,
    establecimiento_publicado,
    reserva
):

    id_res = reserva["id_reserva"]

    rechazo = cambiar_estado(
        client,
        propietario,
        establecimiento_publicado,
        id_res,
        "Rechazada"
    )

    assert rechazo.status_code == 200, rechazo.text

    respuesta = cambiar_estado(
        client,
        propietario,
        establecimiento_publicado,
        id_res,
        "Confirmada"
    )

    assert respuesta.status_code == 409, respuesta.text


def test_no_confirmar_reserva_cancelada(
    client,
    propietario,
    cliente,
    establecimiento_publicado,
    reserva
):

    id_res = reserva["id_reserva"]

    cancelacion = client.patch(
        f"/reservas/mis-reservas/{id_res}/cancelar",
        headers=cliente["headers"],
        json={
            "motivo_cancelacion": "Prueba de estado"
        }
    )

    assert cancelacion.status_code == 200, cancelacion.text

    respuesta = cambiar_estado(
        client,
        propietario,
        establecimiento_publicado,
        id_res,
        "Confirmada"
    )

    assert respuesta.status_code == 409, respuesta.text


def test_estado_invalido(
    client, propietario, establecimiento_publicado, reserva
):

    respuesta = cambiar_estado(
        client,
        propietario,
        establecimiento_publicado,
        reserva["id_reserva"],
        "Estado inexistente"
    )

    assert respuesta.status_code == 422, respuesta.text


def test_cliente_no_puede_confirmar_reserva(
    client, cliente, establecimiento_publicado, reserva
):

    respuesta = cambiar_estado(
        client,
        cliente,
        establecimiento_publicado,
        reserva["id_reserva"],
        "Confirmada"
    )

    assert respuesta.status_code == 403, respuesta.text


def test_trabajador_puede_confirmar_reserva(
    client,
    trabajador,
    personal,
    establecimiento_publicado,
    reserva
):

    respuesta = cambiar_estado(
        client,
        trabajador,
        establecimiento_publicado,
        reserva["id_reserva"],
        "Confirmada"
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["estado"] == "Confirmada"