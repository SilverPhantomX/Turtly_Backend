from concurrent.futures import ThreadPoolExecutor

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from middleware.rate_limit import (
    RateLimitMiddleware,
    obtener_regla
)

from services.rate_limit_service import RateLimiter


@pytest.fixture
def limiter():

    return RateLimiter()


@pytest.fixture
def reloj():

    tiempo = [1000.0]

    return tiempo


@pytest.fixture
def client_limitado():

    app = FastAPI()

    app.add_middleware(
        RateLimitMiddleware,
        enabled=True
    )

    @app.post("/auth/login")
    def login():

        return {"estado": "ok"}

    @app.post("/auth/registro")
    def registro():

        return {"estado": "ok"}

    @app.post("/auth/refresh")
    def refresh():

        return {"estado": "ok"}

    @app.post("/establecimientos/{id_est}/reservas")
    def reservas(id_est: int):

        return {"estado": "ok"}

    @app.get("/")
    def inicio():

        return {"estado": "ok"}

    with TestClient(app) as client:

        yield client


def test_primera_solicitud_permitida(limiter):

    resultado = limiter.comprobar(
        "cliente1", 10, 60
    )

    assert resultado.permitido is True
    assert resultado.restantes == 9


def test_limite_exacto(limiter):

    for _ in range(10):

        resultado = limiter.comprobar(
            "cliente1", 10, 60
        )

        assert resultado.permitido is True

    assert resultado.restantes == 0


def test_superar_limite(limiter):

    for _ in range(10):

        limiter.comprobar(
            "cliente1", 10, 60
        )

    resultado = limiter.comprobar(
        "cliente1", 10, 60
    )

    assert resultado.permitido is False
    assert resultado.restantes == 0


def test_contadores_independientes(limiter):

    limiter.comprobar("cliente1", 1, 60)

    resultado1 = limiter.comprobar(
        "cliente1", 1, 60
    )

    resultado2 = limiter.comprobar(
        "cliente2", 1, 60
    )

    assert resultado1.permitido is False
    assert resultado2.permitido is True


def test_expiracion_limite(reloj):

    limiter = RateLimiter(
        reloj=lambda: reloj[0]
    )

    limiter.comprobar("cliente1", 1, 60)

    resultado = limiter.comprobar(
        "cliente1", 1, 60
    )

    assert resultado.permitido is False

    reloj[0] += 61

    resultado = limiter.comprobar(
        "cliente1", 1, 60
    )

    assert resultado.permitido is True


def test_tiempo_reintento(reloj):

    limiter = RateLimiter(
        reloj=lambda: reloj[0]
    )

    limiter.comprobar("cliente1", 1, 60)

    reloj[0] += 20

    resultado = limiter.comprobar(
        "cliente1", 1, 60
    )

    assert resultado.permitido is False
    assert resultado.reintentar_en == 40


def test_solicitudes_rechazadas_no_extienden_limite(
    reloj
):

    limiter = RateLimiter(
        reloj=lambda: reloj[0]
    )

    limiter.comprobar("cliente1", 1, 60)

    reloj[0] += 50

    resultado = limiter.comprobar(
        "cliente1", 1, 60
    )

    assert resultado.permitido is False
    assert resultado.reintentar_en == 10

    reloj[0] += 11

    resultado = limiter.comprobar(
        "cliente1", 1, 60
    )

    assert resultado.permitido is True


def test_maximo_claves():

    limiter = RateLimiter(max_claves=2)

    assert limiter.comprobar(
        "cliente1", 10, 60
    ).permitido

    assert limiter.comprobar(
        "cliente2", 10, 60
    ).permitido

    assert not limiter.comprobar(
        "cliente3", 10, 60
    ).permitido

    assert len(limiter.contadores) == 2


def test_limpieza_contadores(reloj):

    limiter = RateLimiter(
        reloj=lambda: reloj[0]
    )

    limiter.comprobar("cliente1", 10, 60)

    reloj[0] += 61

    limiter.comprobar("cliente2", 10, 60)

    assert "cliente1" not in limiter.contadores
    assert "cliente2" in limiter.contadores


def test_reiniciar_limitador(limiter):

    limiter.comprobar("cliente1", 1, 60)

    limiter.reiniciar()

    assert limiter.comprobar(
        "cliente1", 1, 60
    ).permitido


def test_concurrencia_limitador(limiter):

    def ejecutar(_):

        return limiter.comprobar(
            "cliente1", 10, 60
        ).permitido

    with ThreadPoolExecutor(
        max_workers=20
    ) as executor:

        resultados = list(
            executor.map(ejecutar, range(50))
        )

    assert resultados.count(True) == 10
    assert resultados.count(False) == 40


@pytest.mark.parametrize(
    "ruta, limite, segundos",
    [
        ("/auth/login", 10, 60),
        ("/auth/registro", 5, 3600),
        ("/auth/refresh", 20, 60),
        ("/auth/logout", 10, 60),
        ("/auth/logout-all", 5, 60)
    ]
)
def test_reglas_especiales(
    ruta, limite, segundos
):

    _, cantidad, periodo = obtener_regla(
        "POST", ruta
    )

    assert cantidad == limite
    assert periodo == segundos


def test_middleware_login(client_limitado):

    for _ in range(10):

        respuesta = client_limitado.post(
            "/auth/login"
        )

        assert respuesta.status_code == 200

    respuesta = client_limitado.post(
        "/auth/login"
    )

    assert respuesta.status_code == 429


def test_middleware_registro(client_limitado):

    for _ in range(5):

        respuesta = client_limitado.post(
            "/auth/registro"
        )

        assert respuesta.status_code == 200

    respuesta = client_limitado.post(
        "/auth/registro"
    )

    assert respuesta.status_code == 429


def test_middleware_cabeceras(client_limitado):

    respuesta = client_limitado.post(
        "/auth/login"
    )

    assert respuesta.headers[
        "X-RateLimit-Limit"
    ] == "10"

    assert respuesta.headers[
        "X-RateLimit-Remaining"
    ] == "9"


def test_middleware_retry_after(client_limitado):

    for _ in range(10):

        client_limitado.post("/auth/login")

    respuesta = client_limitado.post(
        "/auth/login"
    )

    assert respuesta.status_code == 429

    espera = int(
        respuesta.headers["Retry-After"]
    )

    assert 1 <= espera <= 60


def test_middleware_endpoints_independientes(
    client_limitado
):

    for _ in range(10):

        client_limitado.post("/auth/login")

    respuesta = client_limitado.post(
        "/auth/login"
    )

    assert respuesta.status_code == 429

    registro = client_limitado.post(
        "/auth/registro"
    )

    assert registro.status_code == 200


def test_middleware_reservas_comparten_limite(
    client_limitado
):

    for id_est in range(1, 21):

        respuesta = client_limitado.post(
            f"/establecimientos/{id_est}/reservas"
        )

        assert respuesta.status_code == 200

    respuesta = client_limitado.post(
        "/establecimientos/99/reservas"
    )

    assert respuesta.status_code == 429


def test_middleware_ip_falsificada(
    client_limitado
):

    for i in range(10):

        respuesta = client_limitado.post(
            "/auth/login",
            headers={
                "X-Forwarded-For": f"192.0.2.{i + 1}"
            }
        )

        assert respuesta.status_code == 200

    respuesta = client_limitado.post(
        "/auth/login",
        headers={
            "X-Forwarded-For": "192.0.2.200"
        }
    )

    assert respuesta.status_code == 429


def test_middleware_limite_general(
    client_limitado
):

    from config.settings import settings

    for _ in range(
        settings.RATE_LIMIT_DEFAULT_REQUESTS
    ):

        respuesta = client_limitado.get("/")

        assert respuesta.status_code == 200

    respuesta = client_limitado.get("/")

    assert respuesta.status_code == 429