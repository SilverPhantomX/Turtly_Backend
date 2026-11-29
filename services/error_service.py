import logging

from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from starlette.exceptions import HTTPException

from sqlalchemy.exc import (
    SQLAlchemyError,
    OperationalError,
    TimeoutError
)


logger = logging.getLogger("turtly.errores")


def obtener_request_id(request: Request):

    request_id = getattr(
        request.state,
        "request_id",
        None
    )

    if request_id is None:

        request_id = str(uuid4())

        request.state.request_id = request_id

    return request_id


def registrar_error(
    request: Request,
    exc: Exception
):

    ruta = request.scope.get("route")

    ruta_segura = getattr(
        ruta,
        "path",
        "ruta_desconocida"
    )

    logger.error(
        "Error interno | request_id=%s | metodo=%s | ruta=%s | tipo=%s",
        obtener_request_id(request),
        request.method,
        ruta_segura,
        type(exc).__name__
    )


async def manejar_error_http(
    request: Request,
    exc: HTTPException
):

    headers = dict(exc.headers or {})

    headers["X-Request-ID"] = obtener_request_id(
        request
    )

    if exc.status_code >= 500:

        registrar_error(request, exc)

        detalle = (
            "Servicio temporalmente no disponible"
            if exc.status_code == 503
            else "Error interno del servidor"
        )

    else:

        detalle = exc.detail

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": detalle
        },
        headers=headers
    )


async def manejar_error_validacion(
    request: Request,
    exc: RequestValidationError
):

    errores = []

    for error in exc.errors():

        ubicacion = list(error["loc"])

        # El nombre de un campo adicional proviene del cliente.
        # No devolverlo: podria contener informacion sensible.
        if error["type"] == "extra_forbidden" and ubicacion:
            ubicacion[-1] = "campo_adicional"

        errores.append({
            "loc": ubicacion,
            "msg": "Valor invalido",
            "type": error["type"]
        })

    return JSONResponse(
        status_code=422,
        content={
            "detail": errores
        },
        headers={
            "X-Request-ID": obtener_request_id(request)
        }
    )


async def manejar_error_base_datos(
    request: Request,
    exc: SQLAlchemyError
):

    registrar_error(request, exc)

    servicio_no_disponible = isinstance(
        exc,
        (OperationalError, TimeoutError)
    )

    return JSONResponse(
        status_code=(
            503 if servicio_no_disponible else 500
        ),
        content={
            "detail": (
                "Servicio temporalmente no disponible"
                if servicio_no_disponible
                else "Error interno del servidor"
            )
        },
        headers={
            "X-Request-ID": obtener_request_id(request)
        }
    )


async def manejar_error_inesperado(
    request: Request,
    exc: Exception
):

    registrar_error(request, exc)

    return JSONResponse(
        status_code=500,
        content={
            "detail": "Error interno del servidor"
        },
        headers={
            "X-Request-ID": obtener_request_id(request)
        }
    )


def configurar_manejo_errores(app: FastAPI):

    app.add_exception_handler(
        HTTPException,
        manejar_error_http
    )

    app.add_exception_handler(
        RequestValidationError,
        manejar_error_validacion
    )

    app.add_exception_handler(
        SQLAlchemyError,
        manejar_error_base_datos
    )

    app.add_exception_handler(
        Exception,
        manejar_error_inesperado
    )