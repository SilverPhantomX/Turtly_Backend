from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.conexion import engine

from models.membresia_model import Membresia
from models.recurso_model import Recurso

import dependencies.permisos as permisos

from services.concurrencia_service import bloquear_establecimiento

from tests.concurrencia_helper import EscenarioConcurrencia


pytestmark = pytest.mark.concurrencia


@pytest.fixture
def escenario_permisos():

    escenario = EscenarioConcurrencia()

    try:

        escenario.preparar()

        administrador = escenario.crear_usuario(
            "Administrador concurrencia"
        )

        respuesta = escenario.client.post(
            f"{escenario.ruta}/personal",
            headers=escenario.propietario["headers"],
            json={
                "correo": administrador["correo"],
                "rol": "administrador"
            }
        )

        assert respuesta.status_code == 201, respuesta.text

        escenario.administrador = administrador

        escenario.id_membresia = (
            respuesta.json()["id_membresia"]
        )

        yield escenario

    finally:

        escenario.limpiar()


@pytest.mark.parametrize(
    "accion",
    ["desactivar", "reducir_rol"]
)
def test_revocacion_permiso_durante_modificacion(
    escenario_permisos,
    monkeypatch,
    accion
):

    e = escenario_permisos

    permiso_comprobado = Event()

    bloqueo_original = permisos.bloquear_establecimiento

    def bloqueo_observado(db, id_establecimiento):

        if id_establecimiento == e.id_establecimiento:

            permiso_comprobado.set()

        return bloqueo_original(
            db,
            id_establecimiento
        )

    monkeypatch.setattr(
        permisos,
        "bloquear_establecimiento",
        bloqueo_observado
    )

    def modificar_recurso():

        return e.client.patch(
            f"{e.ruta}/recursos/{e.recurso1}",
            headers=e.administrador["headers"],
            json={
                "nombre": "Nombre no autorizado"
            }
        )

    with ThreadPoolExecutor(max_workers=1) as executor:

        with Session(engine) as db:

            assert bloquear_establecimiento(
                db,
                e.id_establecimiento
            )

            tarea = executor.submit(modificar_recurso)

            try:

                assert permiso_comprobado.wait(timeout=15)

                membresia = db.get(
                    Membresia,
                    e.id_membresia
                )

                assert membresia is not None

                if accion == "desactivar":

                    membresia.activo = False

                else:

                    membresia.rol = "trabajador"

                db.commit()

            finally:

                db.rollback()

        respuesta = tarea.result(timeout=30)

    assert respuesta.status_code == 403, respuesta.text

    with Session(engine) as db:

        recurso = db.get(
            Recurso,
            e.recurso1
        )

        assert recurso.nombre == "Sala 1"


def test_modificacion_con_permiso_vigente(
    escenario_permisos
):

    e = escenario_permisos

    respuesta = e.client.patch(
        f"{e.ruta}/recursos/{e.recurso1}",
        headers=e.administrador["headers"],
        json={
            "nombre": "Nombre autorizado"
        }
    )

    assert respuesta.status_code == 200, respuesta.text

    with Session(engine) as db:

        recurso = db.get(
            Recurso,
            e.recurso1
        )

        assert recurso.nombre == "Nombre autorizado"


def test_permiso_retirado_no_permite_publicar(
    escenario_permisos
):

    e = escenario_permisos

    respuesta = e.client.patch(
        f"{e.ruta}/personal/{e.id_membresia}/desactivar",
        headers=e.propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    respuesta = e.client.patch(
        f"{e.ruta}/publicar",
        headers=e.administrador["headers"]
    )

    assert respuesta.status_code == 403, respuesta.text