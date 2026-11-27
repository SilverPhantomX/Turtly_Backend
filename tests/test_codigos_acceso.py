import re

from datetime import timedelta


def test_reserva_pendiente_sin_codigo(reserva):

    assert reserva["estado"] == "Pendiente"
    assert reserva["codigo_acceso"] is None


def test_confirmacion_automatica(reserva_confirmada):

    assert reserva_confirmada["estado"] == "Confirmada"
    assert reserva_confirmada["fecha_confirmacion"] is not None


def test_generacion_codigo_acceso(reserva_confirmada):

    codigo = reserva_confirmada["codigo_acceso"]

    assert codigo is not None
    assert len(codigo) == 10


def test_formato_codigo_acceso(reserva_confirmada):

    codigo = reserva_confirmada["codigo_acceso"]

    assert re.fullmatch(r"[0-9A-F]{10}", codigo)


def test_codigos_acceso_diferentes(
    reserva_confirmada,
    crear_reserva,
    cliente2,
    inicio_reserva
):

    respuesta = crear_reserva(
        cliente2,
        inicio=inicio_reserva + timedelta(hours=1)
    )

    assert respuesta.status_code == 201, respuesta.text

    segunda = respuesta.json()

    assert segunda["estado"] == "Confirmada"
    assert segunda["codigo_acceso"] is not None

    assert segunda["codigo_acceso"] != (
        reserva_confirmada["codigo_acceso"]
    )


def test_confirmacion_sin_requerir_codigo(
    client,
    propietario,
    establecimiento_publicado,
    crear_reserva,
    cliente
):

    id_est = establecimiento_publicado["id_establecimiento"]

    configuracion = client.patch(
        f"/establecimientos/{id_est}/configuracion",
        headers=propietario["headers"],
        json={
            "confirmacion_automatica": True,
            "requiere_codigo_acceso": False
        }
    )

    assert configuracion.status_code == 200, configuracion.text

    respuesta = crear_reserva(cliente)

    assert respuesta.status_code == 201, respuesta.text

    datos = respuesta.json()

    assert datos["estado"] == "Confirmada"
    assert datos["codigo_acceso"] is None