from datetime import datetime, timedelta, time
from zoneinfo import ZoneInfo


def consultar_disponibilidad(
    client,
    establecimiento,
    servicio,
    fecha,
    personas=2,
    id_recurso=None
):

    id_est = establecimiento["id_establecimiento"]

    parametros = {
        "id_servicio": servicio["id_servicio"],
        "fecha": fecha.isoformat(),
        "cantidad_personas": personas
    }

    if id_recurso is not None:
        parametros["id_recurso"] = id_recurso

    respuesta = client.get(
        f"/establecimientos/{id_est}/disponibilidad",
        params=parametros
    )

    assert respuesta.status_code == 200, respuesta.text

    return respuesta.json()["horarios"]


def test_disponibilidad_sin_reservas(
    client, establecimiento_publicado, servicio, fecha_reserva
):

    horarios = consultar_disponibilidad(
        client,
        establecimiento_publicado,
        servicio,
        fecha_reserva
    )

    assert len(horarios) == 17

    zona = ZoneInfo("America/Santiago")

    primero = datetime.fromisoformat(
        horarios[0]["fecha_inicio"]
    ).astimezone(zona)

    ultimo = datetime.fromisoformat(
        horarios[-1]["fecha_inicio"]
    ).astimezone(zona)

    assert primero.time() == time(9, 0)
    assert ultimo.time() == time(17, 0)


def test_disponibilidad_capacidad_insuficiente(
    client, establecimiento_publicado, servicio, fecha_reserva
):

    horarios = consultar_disponibilidad(
        client,
        establecimiento_publicado,
        servicio,
        fecha_reserva,
        personas=5
    )

    assert horarios == []


def test_disponibilidad_capacidad_maxima(
    client, establecimiento_publicado, servicio, fecha_reserva
):

    horarios = consultar_disponibilidad(
        client,
        establecimiento_publicado,
        servicio,
        fecha_reserva,
        personas=4
    )

    assert len(horarios) == 17


def test_disponibilidad_dia_cerrado(
    client, establecimiento_publicado, servicio, fecha_reserva
):

    horarios = consultar_disponibilidad(
        client,
        establecimiento_publicado,
        servicio,
        fecha_reserva + timedelta(days=1)
    )

    assert horarios == []


def test_disponibilidad_recurso_especifico(
    client, establecimiento_publicado,
    servicio, fecha_reserva, recurso
):

    horarios = consultar_disponibilidad(
        client,
        establecimiento_publicado,
        servicio,
        fecha_reserva,
        id_recurso=recurso["id_recurso"]
    )

    assert len(horarios) == 17

    for horario in horarios:

        assert horario["cantidad_recursos_disponibles"] == 1

        assert horario["recursos"][0]["id_recurso"] == (
            recurso["id_recurso"]
        )


def test_disponibilidad_con_bloqueo(
    client, establecimiento_publicado,
    servicio, fecha_reserva, recurso, crear_bloqueo
):

    crear_bloqueo(recurso["id_recurso"])

    horarios = consultar_disponibilidad(
        client,
        establecimiento_publicado,
        servicio,
        fecha_reserva
    )

    assert len(horarios) == 14

    horas_inicio = {
        datetime.fromisoformat(h["fecha_inicio"])
        .astimezone(ZoneInfo("America/Santiago"))
        .time()
        for h in horarios
    }

    assert time(9, 30) not in horas_inicio
    assert time(10, 0) not in horas_inicio
    assert time(10, 30) not in horas_inicio
    assert time(11, 0) in horas_inicio


def test_disponibilidad_recuperada(
    client, propietario, establecimiento_publicado,
    servicio, fecha_reserva, recurso, crear_bloqueo
):

    bloqueo = crear_bloqueo(recurso["id_recurso"])

    id_est = establecimiento_publicado["id_establecimiento"]
    id_bloq = bloqueo["id_bloqueo"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/bloqueos/{id_bloq}/desactivar",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    horarios = consultar_disponibilidad(
        client,
        establecimiento_publicado,
        servicio,
        fecha_reserva
    )

    assert len(horarios) == 17