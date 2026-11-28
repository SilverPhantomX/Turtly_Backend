import re

from fastapi import Request
from fastapi.responses import JSONResponse

from starlette.middleware.base import BaseHTTPMiddleware

from config.settings import settings
from services.rate_limit_service import RateLimiter


LIMITES_ESPECIALES = {
    ("POST", "/auth/login"): (10, 60),
    ("POST", "/auth/registro"): (5, 3600),
    ("POST", "/auth/refresh"): (20, 60),
    ("POST", "/auth/logout"): (10, 60),
    ("POST", "/auth/logout-all"): (5, 60)
}


PATRON_RESERVAS = re.compile(
    r"^/establecimientos/[0-9]+/reservas$"
)


def obtener_regla(metodo, ruta):

    ruta = ruta.rstrip("/") or "/"

    regla = LIMITES_ESPECIALES.get(
        (metodo, ruta)
    )

    if regla is not None:

        limite, segundos = regla

        return ruta, limite, segundos

    if (
        metodo == "POST"
        and PATRON_RESERVAS.fullmatch(ruta)
    ):

        return (
            "/establecimientos/{id}/reservas",
            20,
            60
        )

    return (
        "general",
        settings.RATE_LIMIT_DEFAULT_REQUESTS,
        settings.RATE_LIMIT_DEFAULT_SECONDS
    )


class RateLimitMiddleware(BaseHTTPMiddleware):

    def __init__(
        self,
        app,
        enabled: bool = True
    ):

        super().__init__(app)

        self.enabled = enabled

        self.limiter = RateLimiter(
            max_claves=settings.RATE_LIMIT_MAX_KEYS
        )


    async def dispatch(
        self,
        request: Request,
        call_next
    ):

        if not self.enabled:

            return await call_next(request)

        if request.method == "OPTIONS":

            return await call_next(request)

        ip = (
            request.client.host
            if request.client
            else "desconocida"
        )

        ruta = request.url.path

        grupo, limite, segundos = obtener_regla(
            request.method,
            ruta
        )

        resultado = self.limiter.comprobar(
            clave=f"{ip}:{grupo}",
            limite=limite,
            segundos=segundos
        )

        headers = {
            "X-RateLimit-Limit": str(
                resultado.limite
            ),
            "X-RateLimit-Remaining": str(
                resultado.restantes
            ),
            "X-RateLimit-Reset-After": str(
                resultado.reintentar_en
            )
        }

        if not resultado.permitido:

            headers["Retry-After"] = str(
                resultado.reintentar_en
            )

            return JSONResponse(
                status_code=429,
                content={
                    "detail": (
                        "Demasiadas solicitudes. "
                        "Intente nuevamente mas tarde."
                    )
                },
                headers=headers
            )

        respuesta = await call_next(request)

        respuesta.headers.update(headers)

        return respuesta