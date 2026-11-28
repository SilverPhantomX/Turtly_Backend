import asyncio

from threading import Event
from unittest.mock import MagicMock

import workers.expiracion_worker as worker


def preparar_sesiones(
    monkeypatch,
    establecimientos
):

    sesiones = []

    def crear_sesion(*args, **kwargs):

        db = MagicMock()

        db.__enter__.return_value = db

        sesiones.append(db)

        return db

    monkeypatch.setattr(
        worker,
        "Session",
        crear_sesion
    )

    monkeypatch.setattr(
        worker,
        "obtener_establecimientos_con_reservas_vencidas",
        lambda db, limite: establecimientos
    )

    return sesiones

def test_worker_sin_reservas_vencidas(
    monkeypatch
):

    preparar_sesiones(
        monkeypatch,
        []
    )

    assert worker.procesar_expiraciones() == 0


def test_worker_procesa_establecimiento(
    monkeypatch
):

    sesiones = preparar_sesiones(
        monkeypatch,
        [1]
    )

    monkeypatch.setattr(
        worker,
        "expirar_reservas_establecimiento",
        lambda db, identificador: 3
    )

    assert worker.procesar_expiraciones() == 3

    sesiones[1].commit.assert_called_once()


def test_worker_procesa_varios_establecimientos(
    monkeypatch
):

    sesiones = preparar_sesiones(
        monkeypatch,
        [1, 2, 3]
    )

    monkeypatch.setattr(
        worker,
        "expirar_reservas_establecimiento",
        lambda db, identificador: 2
    )

    assert worker.procesar_expiraciones() == 6

    for sesion in sesiones[1:]:

        sesion.commit.assert_called_once()


def test_worker_continua_despues_de_error(
    monkeypatch
):

    sesiones = preparar_sesiones(
        monkeypatch,
        [1, 2]
    )

    def expirar(db, identificador):

        if identificador == 1:

            raise RuntimeError("Error de prueba")

        return 4

    monkeypatch.setattr(
        worker,
        "expirar_reservas_establecimiento",
        expirar
    )

    assert worker.procesar_expiraciones() == 4

    sesiones[1].rollback.assert_called_once()

    sesiones[2].commit.assert_called_once()


def test_worker_no_registra_secretos(
    monkeypatch,
    caplog
):

    preparar_sesiones(
        monkeypatch,
        [1]
    )

    def expirar(db, identificador):

        raise RuntimeError(
            "SECRETO_PRUEBA"
        )

    monkeypatch.setattr(
        worker,
        "expirar_reservas_establecimiento",
        expirar
    )

    worker.procesar_expiraciones()

    assert "RuntimeError" in caplog.text

    assert "SECRETO_PRUEBA" not in caplog.text


def test_worker_respeta_limite(
    monkeypatch
):

    preparar_sesiones(
        monkeypatch,
        []
    )

    limites = []

    def obtener(db, limite):

        limites.append(limite)

        return []

    monkeypatch.setattr(
        worker,
        "obtener_establecimientos_con_reservas_vencidas",
        obtener
    )

    worker.procesar_expiraciones(
        limite=25
    )

    assert limites == [25]
    
def test_worker_no_procesa_si_esta_detenido(
    monkeypatch
):

    sesiones = preparar_sesiones(
        monkeypatch,
        [1]
    )

    detener = Event()

    detener.set()

    cantidad = worker.procesar_expiraciones(
        detener=detener
    )

    assert cantidad == 0

    assert sesiones == []


def test_worker_ejecucion_y_detencion(
    monkeypatch
):

    llamadas = []

    async def escenario():

        detener = asyncio.Event()

        detener_hilo = Event()

        loop = asyncio.get_running_loop()

        def procesar(limite, evento):

            llamadas.append(limite)

            evento.set()

            loop.call_soon_threadsafe(
                detener.set
            )

            return 1

        monkeypatch.setattr(
            worker,
            "procesar_expiraciones",
            procesar
        )

        await asyncio.wait_for(
            worker.ejecutar_worker_expiracion(
                detener,
                detener_hilo
            ),
            timeout=5
        )

    asyncio.run(escenario())

    assert len(llamadas) == 1