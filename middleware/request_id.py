from uuid import uuid4
from contextvars import ContextVar

from fastapi import Request

from starlette.middleware.base import BaseHTTPMiddleware


request_id_context = ContextVar(
    "request_id",
    default=None
)


def obtener_request_id_actual():

    return request_id_context.get()


class RequestIDMiddleware(BaseHTTPMiddleware):

    async def dispatch(
        self,
        request: Request,
        call_next
    ):

        request_id = str(uuid4())

        request.state.request_id = request_id

        contexto = request_id_context.set(
            request_id
        )

        try:

            respuesta = await call_next(request)

            respuesta.headers["X-Request-ID"] = request_id

            return respuesta

        finally:

            request_id_context.reset(contexto)