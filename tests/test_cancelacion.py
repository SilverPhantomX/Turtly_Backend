from datetime import timedelta

from tests.test_disponibilidad import consultar_disponibilidad


def test_cancelar_reserva_cliente(client, cliente, reserva):

    id_res = reserva["id_reserva"]

    respuesta = client.patch(
        f"/reservas/mis-reservas/{id_res}/cancelar",
        headers=cliente["headers"],
        json={
            "motivo_cancelacion": "Cambio de planes"
        }
    )

    assert respuesta.status_code == 200, respuesta.text

    datos = respuesta.json()

    assert datos["estado"] == "Cancelada"
    assert datos["fecha_cancelacion"] is not None
    assert datos["motivo_cancelacion"] == "Cambio de planes"


def test_cancelacion_libera_disponibilidad(
    client,
    cliente,
    establecimiento_publicado,
    servicio,
    fecha_reserva,
    reserva
):

    id_res = reserva["id_reserva"]

    antes = consultar_disponibilidad(
        client,
        establecimiento_publicado,
        servicio,
        fecha_reserva
    )

    assert len(antes) == 14

    respuesta = client.patch(
        f"/reservas/mis-reservas/{id_res}/cancelar",
        headers=cliente["headers"],
        json={
            "motivo_cancelacion": "Liberar horario"
        }
    )

    assert respuesta.status_code == 200, respuesta.text

    despues = consultar_disponibilidad(
        client,
        establecimiento_publicado,
        servicio,
        fecha_reserva
    )

    assert len(despues) == 17


def test_horario_cancelado_se_puede_reservar(
    client, cliente, cliente2, reserva, crear_reserva
):

    id_res = reserva["id_reserva"]

    cancelacion = client.patch(
        f"/reservas/mis-reservas/{id_res}/cancelar",
        headers=cliente["headers"],
        json={
            "motivo_cancelacion": "Prueba de disponibilidad"
        }
    )

    assert cancelacion.status_code == 200, cancelacion.text

    respuesta = crear_reserva(cliente2)

    assert respuesta.status_code == 201, respuesta.text


def test_cancelar_reserva_ajena(
    client, cliente2, reserva
):

    id_res = reserva["id_reserva"]

    respuesta = client.patch(
        f"/reservas/mis-reservas/{id_res}/cancelar",
        headers=cliente2["headers"],
        json={
            "motivo_cancelacion": "Sin permiso"
        }
    )

    assert respuesta.status_code == 404, respuesta.text


def test_cancelar_reserva_dos_veces(
    client, cliente, reserva
):

    id_res = reserva["id_reserva"]

    ruta = f"/reservas/mis-reservas/{id_res}/cancelar"

    primera = client.patch(
        ruta,
        headers=cliente["headers"],
        json={
            "motivo_cancelacion": "Primera cancelacion"
        }
    )

    assert primera.status_code == 200, primera.text

    segunda = client.patch(
        ruta,
        headers=cliente["headers"],
        json={
            "motivo_cancelacion": "Segunda cancelacion"
        }
    )

    assert segunda.status_code == 409, segunda.text


def test_cancelacion_no_permitida(
    client,
    propietario,
    cliente,
    establecimiento_publicado,
    reserva
):

    id_est = establecimiento_publicado["id_establecimiento"]
    id_res = reserva["id_reserva"]

    configuracion = client.patch(
        f"/establecimientos/{id_est}/configuracion",
        headers=propietario["headers"],
        json={
            "permite_cancelacion": False
        }
    )

    assert configuracion.status_code == 200, configuracion.text

    respuesta = client.patch(
        f"/reservas/mis-reservas/{id_res}/cancelar",
        headers=cliente["headers"],
        json={
            "motivo_cancelacion": "Cancelacion no permitida"
        }
    )

    assert respuesta.status_code in (403, 409), respuesta.text


def test_cancelacion_elimina_codigo(
    client, cliente, reserva_confirmada
):

    id_res = reserva_confirmada["id_reserva"]

    assert reserva_confirmada["codigo_acceso"] is not None

    respuesta = client.patch(
        f"/reservas/mis-reservas/{id_res}/cancelar",
        headers=cliente["headers"],
        json={
            "motivo_cancelacion": "Reserva confirmada cancelada"
        }
    )

    assert respuesta.status_code == 200, respuesta.text

    datos = respuesta.json()

    assert datos["estado"] == "Cancelada"
    assert datos["codigo_acceso"] is None


def test_cancelacion_administrativa(
    client, propietario, establecimiento_publicado, reserva
):

    id_est = establecimiento_publicado["id_establecimiento"]
    id_res = reserva["id_reserva"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/reservas/admin/{id_res}/cancelar",
        headers=propietario["headers"],
        json={
            "motivo_cancelacion": "Mantenimiento del recurso"
        }
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["estado"] == "Cancelada"


def test_cancelacion_admin_sin_motivo(
    client, propietario, establecimiento_publicado, reserva
):

    id_est = establecimiento_publicado["id_establecimiento"]
    id_res = reserva["id_reserva"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/reservas/admin/{id_res}/cancelar",
        headers=propietario["headers"],
        json={}
    )

    assert respuesta.status_code == 422, respuesta.text


def test_cancelacion_admin_ignora_restriccion_cliente(
    client,
    propietario,
    establecimiento_publicado,
    reserva
):

    id_est = establecimiento_publicado["id_establecimiento"]
    id_res = reserva["id_reserva"]

    configuracion = client.patch(
        f"/establecimientos/{id_est}/configuracion",
        headers=propietario["headers"],
        json={
            "permite_cancelacion": False
        }
    )

    assert configuracion.status_code == 200, configuracion.text

    respuesta = client.patch(
        f"/establecimientos/{id_est}/reservas/admin/{id_res}/cancelar",
        headers=propietario["headers"],
        json={
            "motivo_cancelacion": "Cierre de emergencia"
        }
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["estado"] == "Cancelada"