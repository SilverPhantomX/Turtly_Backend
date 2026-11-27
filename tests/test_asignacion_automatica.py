import pytest


@pytest.mark.parametrize(
    "personas, sala_esperada",
    [
        (2, "pequena"),
        (3, "mediana"),
        (4, "mediana"),
        (5, "grande"),
        (10, "grande")
    ]
)
def test_asignacion_por_capacidad(
    escenario_automatico,
    crear_reserva,
    cliente,
    personas,
    sala_esperada
):

    respuesta = crear_reserva(
        cliente,
        cantidad_personas=personas,
        automatica=True
    )

    assert respuesta.status_code == 201, respuesta.text

    assert respuesta.json()["id_recurso"] == (
        escenario_automatico[sala_esperada]["id_recurso"]
    )


def test_asignacion_recurso_alternativo(
    escenario_automatico,
    crear_reserva,
    cliente,
    cliente2
):

    primera = crear_reserva(
        cliente,
        automatica=True
    )

    assert primera.status_code == 201, primera.text

    assert primera.json()["id_recurso"] == (
        escenario_automatico["pequena"]["id_recurso"]
    )

    segunda = crear_reserva(
        cliente2,
        automatica=True
    )

    assert segunda.status_code == 201, segunda.text

    assert segunda.json()["id_recurso"] == (
        escenario_automatico["mediana"]["id_recurso"]
    )


def test_asignacion_sin_capacidad(
    escenario_automatico,
    crear_reserva,
    cliente
):

    respuesta = crear_reserva(
        cliente,
        cantidad_personas=11,
        automatica=True
    )

    assert respuesta.status_code in (409, 422), respuesta.text


def test_asignacion_automatica_rechaza_recurso_manual(
    escenario_automatico,
    crear_reserva,
    cliente
):

    respuesta = crear_reserva(
        cliente,
        id_recurso=escenario_automatico["pequena"]["id_recurso"]
    )

    assert respuesta.status_code == 422, respuesta.text


def test_asignacion_evitar_recurso_bloqueado(
    escenario_automatico,
    crear_reserva,
    crear_bloqueo,
    cliente
):

    crear_bloqueo(
        escenario_automatico["pequena"]["id_recurso"]
    )

    respuesta = crear_reserva(
        cliente,
        automatica=True
    )

    assert respuesta.status_code == 201, respuesta.text

    assert respuesta.json()["id_recurso"] == (
        escenario_automatico["mediana"]["id_recurso"]
    )


def test_asignacion_sin_recursos_disponibles(
    escenario_automatico,
    crear_reserva,
    crear_usuario
):

    for sala in ("pequena", "mediana", "grande"):

        usuario = crear_usuario()

        respuesta = crear_reserva(
            usuario,
            automatica=True
        )

        assert respuesta.status_code == 201, respuesta.text

        assert respuesta.json()["id_recurso"] == (
            escenario_automatico[sala]["id_recurso"]
        )

    ultimo_cliente = crear_usuario()

    respuesta = crear_reserva(
        ultimo_cliente,
        automatica=True
    )

    assert respuesta.status_code == 409, respuesta.text