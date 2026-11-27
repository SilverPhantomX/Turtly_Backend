import pytest

from sqlalchemy import text, select, insert
from sqlalchemy.exc import IntegrityError

from database.conexion import engine
from models.reserva_model import Reserva

from tests.concurrencia_helper import (
    EscenarioConcurrencia,
    ejecutar_simultaneamente
)

pytestmark = pytest.mark.concurrencia

@pytest.fixture
def escenario_concurrencia():

    escenario = EscenarioConcurrencia()

    try:

        escenario.preparar()

        yield escenario

    finally:

        escenario.limpiar()


# PRUEBA 1: MISMO RECURSO SIMULTANEAMENTE

def test_reservas_simultaneas_mismo_recurso(
    escenario_concurrencia
):

    e = escenario_concurrencia

    respuestas = ejecutar_simultaneamente(
        e.solicitud_reserva(e.cliente1),
        e.solicitud_reserva(e.cliente2)
    )

    codigos = sorted(
        r.status_code for r in respuestas
    )

    assert codigos == [201, 409], [
        r.text for r in respuestas
    ]

    assert e.contar_reservas() == 1


# PRUEBA 2: RECURSOS DIFERENTES

def test_reservas_simultaneas_distintos_recursos(
    escenario_concurrencia
):

    e = escenario_concurrencia

    recurso2 = e.crear_recurso("Sala 2", 6)

    respuestas = ejecutar_simultaneamente(
        e.solicitud_reserva(
            e.cliente1,
            e.recurso1
        ),
        e.solicitud_reserva(
            e.cliente2,
            recurso2
        )
    )

    assert all(
        r.status_code == 201
        for r in respuestas
    ), [r.text for r in respuestas]

    recursos = {
        r.json()["id_recurso"]
        for r in respuestas
    }

    assert recursos == {
        e.recurso1,
        recurso2
    }

    assert e.contar_reservas() == 2


# PRUEBA 3: ASIGNACION AUTOMATICA

def test_asignacion_automatica_simultanea(
    escenario_concurrencia
):

    e = escenario_concurrencia

    recurso2 = e.crear_recurso("Sala 2", 6)

    configuracion = e.client.patch(
        f"{e.ruta}/configuracion",
        headers=e.propietario["headers"],
        json={
            "modo_asignacion": "automatica"
        }
    )

    assert configuracion.status_code == 200, (
        configuracion.text
    )

    respuestas = ejecutar_simultaneamente(
        e.solicitud_reserva(
            e.cliente1,
            automatica=True
        ),
        e.solicitud_reserva(
            e.cliente2,
            automatica=True
        )
    )

    assert all(
        r.status_code == 201
        for r in respuestas
    ), [r.text for r in respuestas]

    recursos = {
        r.json()["id_recurso"]
        for r in respuestas
    }

    assert recursos == {
        e.recurso1,
        recurso2
    }

    assert e.contar_reservas() == 2


# PRUEBA 4: RESERVA CONTRA BLOQUEO

def test_reserva_y_bloqueo_simultaneos(
    escenario_concurrencia
):

    e = escenario_concurrencia

    solicitud_bloqueo = (
        "POST",
        f"{e.ruta}/bloqueos",
        {
            "headers": e.propietario["headers"],
            "json": {
                "id_recurso": e.recurso1,
                "fecha_inicio": e.inicio.isoformat(),
                "fecha_termino": e.termino.isoformat(),
                "motivo": "Bloqueo simultaneo"
            }
        }
    )

    respuestas = ejecutar_simultaneamente(
        e.solicitud_reserva(e.cliente1),
        solicitud_bloqueo
    )

    codigos = sorted(
        r.status_code for r in respuestas
    )

    assert codigos == [201, 409], [
        r.text for r in respuestas
    ]

    assert (
        e.contar_reservas()
        + e.contar_bloqueos()
    ) == 1


# PRUEBA 5: RESERVA CONTRA DESACTIVACION

def test_reserva_y_desactivacion_simultaneas(
    escenario_concurrencia
):

    e = escenario_concurrencia

    solicitud_desactivar = (
        "PATCH",
        f"{e.ruta}/recursos/{e.recurso1}/desactivar",
        {
            "headers": e.propietario["headers"]
        }
    )

    reserva, desactivacion = ejecutar_simultaneamente(
        e.solicitud_reserva(e.cliente1),
        solicitud_desactivar
    )

    if reserva.status_code == 201:

        assert desactivacion.status_code == 409, (
            desactivacion.text
        )

        assert e.contar_reservas() == 1

    else:

        assert desactivacion.status_code == 200, (
            desactivacion.text
        )

        assert reserva.status_code in (
            404, 409, 422
        ), reserva.text

        assert e.contar_reservas() == 0

    with engine.connect() as conexion:

        activo = conexion.execute(
            text("""
                SELECT activo
                FROM recursos
                WHERE id_recurso = :id
            """),
            {"id": e.recurso1}
        ).scalar_one()

    if e.contar_reservas() == 1:

        assert activo is True

    else:

        assert activo is False


# PRUEBA 6: RESTRICCION DIRECTA DE POSTGRESQL

def test_postgresql_impide_reservas_superpuestas(
    escenario_concurrencia
):

    e = escenario_concurrencia

    metodo, ruta, datos = e.solicitud_reserva(
        e.cliente1
    )

    respuesta = e.client.request(
        metodo,
        ruta,
        **datos
    )

    assert respuesta.status_code == 201, respuesta.text

    id_reserva = respuesta.json()["id_reserva"]

    tabla = Reserva.__table__

    with engine.connect() as conexion:

        original = conexion.execute(
            select(tabla).where(
                tabla.c.id_reserva == id_reserva
            )
        ).mappings().one()

        duplicado = dict(original)

    duplicado.pop("id_reserva")

    duplicado["id_usuario"] = (
        e.cliente2["id_usuario"]
    )

    duplicado["codigo_acceso"] = None

    with pytest.raises(IntegrityError) as error:

        with engine.begin() as conexion:

            conexion.execute(
                insert(tabla).values(**duplicado)
            )

    assert error.value.orig.sqlstate == "23P01"

    assert (
        error.value.orig.diag.constraint_name
        == "evitar_reservas_superpuestas"
    )

    assert e.contar_reservas() == 1