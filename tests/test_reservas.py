from datetime import datetime, timedelta
from decimal import Decimal

from tests.test_disponibilidad import consultar_disponibilidad


def test_crear_reserva(reserva, cliente, recurso, servicio):

    assert reserva["id_reserva"] > 0
    assert reserva["id_usuario"] == cliente["id_usuario"]
    assert reserva["id_recurso"] == recurso["id_recurso"]
    assert reserva["id_servicio"] == servicio["id_servicio"]
    assert reserva["estado"] == "Pendiente"


def test_precio_reserva(reserva):

    assert Decimal(str(reserva["precio"])) == Decimal("5000")
    assert reserva["moneda"] == "CLP"


def test_duracion_reserva(reserva):

    inicio = datetime.fromisoformat(reserva["fecha_inicio"])
    termino = datetime.fromisoformat(reserva["fecha_termino"])

    assert termino - inicio == timedelta(minutes=60)


def test_reserva_superpuesta(
    reserva, crear_reserva, cliente2
):

    respuesta = crear_reserva(cliente2)

    assert respuesta.status_code == 409, respuesta.text


def test_reserva_superposicion_parcial(
    reserva, crear_reserva, cliente2, inicio_reserva
):

    respuesta = crear_reserva(
        cliente2,
        inicio=inicio_reserva + timedelta(minutes=30)
    )

    assert respuesta.status_code == 409, respuesta.text


def test_reservas_consecutivas(
    reserva, crear_reserva, cliente2, inicio_reserva
):

    respuesta = crear_reserva(
        cliente2,
        inicio=inicio_reserva + timedelta(hours=1)
    )

    assert respuesta.status_code == 201, respuesta.text


def test_reserva_capacidad_insuficiente(
    crear_reserva, cliente
):

    respuesta = crear_reserva(
        cliente,
        cantidad_personas=5
    )

    assert respuesta.status_code in (409, 422), respuesta.text


def test_reserva_cantidad_invalida(
    crear_reserva, cliente
):

    respuesta = crear_reserva(
        cliente,
        cantidad_personas=0
    )

    assert respuesta.status_code == 422, respuesta.text


def test_reserva_fuera_de_horario(
    crear_reserva, cliente, inicio_reserva
):

    respuesta = crear_reserva(
        cliente,
        inicio=inicio_reserva.replace(hour=20)
    )

    assert respuesta.status_code == 409, respuesta.text


def test_reserva_en_el_pasado(
    crear_reserva, cliente, inicio_reserva
):

    respuesta = crear_reserva(
        cliente,
        inicio=inicio_reserva - timedelta(days=7)
    )

    assert respuesta.status_code in (409, 422), respuesta.text


def test_reserva_sin_autenticacion(
    client, establecimiento_publicado,
    recurso, servicio, inicio_reserva
):

    id_est = establecimiento_publicado["id_establecimiento"]

    respuesta = client.post(
        f"/establecimientos/{id_est}/reservas",
        json={
            "id_servicio": servicio["id_servicio"],
            "id_recurso": recurso["id_recurso"],
            "fecha_inicio": inicio_reserva.isoformat(),
            "cantidad_personas": 2
        }
    )

    assert respuesta.status_code == 401, respuesta.text


def test_reserva_con_bloqueo(
    crear_reserva, cliente, recurso, crear_bloqueo
):

    crear_bloqueo(recurso["id_recurso"])

    respuesta = crear_reserva(cliente)

    assert respuesta.status_code == 409, respuesta.text


def test_reserva_reduce_disponibilidad(
    client, establecimiento_publicado,
    servicio, fecha_reserva, reserva
):

    horarios = consultar_disponibilidad(
        client,
        establecimiento_publicado,
        servicio,
        fecha_reserva
    )

    assert len(horarios) == 14


def test_reserva_sin_recurso_en_modo_manual(
    crear_reserva, cliente
):

    respuesta = crear_reserva(
        cliente,
        automatica=True
    )

    assert respuesta.status_code == 422, respuesta.text


def test_limite_reservas_activas(
    client, propietario, establecimiento_publicado,
    crear_reserva, cliente, inicio_reserva
):

    id_est = establecimiento_publicado["id_establecimiento"]

    configuracion = client.patch(
        f"/establecimientos/{id_est}/configuracion",
        headers=propietario["headers"],
        json={
            "max_reservas_activas": 2
        }
    )

    assert configuracion.status_code == 200, configuracion.text

    for horas in (0, 1):

        respuesta = crear_reserva(
            cliente,
            inicio=inicio_reserva + timedelta(hours=horas)
        )

        assert respuesta.status_code == 201, respuesta.text

    tercera = crear_reserva(
        cliente,
        inicio=inicio_reserva + timedelta(hours=2)
    )

    assert tercera.status_code == 409, tercera.text