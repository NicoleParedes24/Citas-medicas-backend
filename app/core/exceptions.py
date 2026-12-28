from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException


class ErrorAplicacion(Exception):
    def __init__(self, mensaje: str, codigo: int, campo: str | None = None):
        self.mensaje = mensaje
        self.codigo = codigo
        self.campo = campo
        super().__init__(mensaje)


class NoEncontradoError(ErrorAplicacion):
    def __init__(self, mensaje: str = "No se encontró el recurso"):
        super().__init__(mensaje, 404)


class ConflictoError(ErrorAplicacion):
    def __init__(self, mensaje: str = "El recurso ya existe o entra en conflicto", campo: str | None = None):
        super().__init__(mensaje, 409, campo)


class ReglaNegocioError(ErrorAplicacion):
    def __init__(self, mensaje: str, campo: str | None = None):
        super().__init__(mensaje, 422, campo)


class NoAutorizadoError(ErrorAplicacion):
    def __init__(self, mensaje: str = "Autenticación requerida"):
        super().__init__(mensaje, 401)


class PermisoDenegadoError(ErrorAplicacion):
    def __init__(self, mensaje: str = "No tienes permiso para realizar esta acción"):
        super().__init__(mensaje, 403)


def _error(codigo: int, mensaje: str, campo: str | None = None) -> dict:
    return {"data": [], "errors": [{"codigo": codigo, "mensaje": mensaje, "campo": campo}]}


def registrar_manejadores(app: FastAPI) -> None:
    @app.exception_handler(ErrorAplicacion)
    async def error_aplicacion_handler(_: Request, exc: ErrorAplicacion) -> JSONResponse:
        return JSONResponse(status_code=exc.codigo, content=_error(exc.codigo, exc.mensaje, exc.campo))

    @app.exception_handler(RequestValidationError)
    async def validacion_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        detalle = exc.errors()[0] if exc.errors() else {}
        campo = ".".join(str(parte) for parte in detalle.get("loc", []) if parte != "body") or None
        mensaje = detalle.get("msg", "Los datos enviados no son válidos")
        return JSONResponse(status_code=422, content=_error(422, mensaje, campo))

    @app.exception_handler(HTTPException)
    async def http_error_handler(_: Request, exc: HTTPException) -> JSONResponse:
        mensaje = exc.detail if isinstance(exc.detail, str) else "La solicitud no se pudo completar"
        return JSONResponse(status_code=exc.status_code, content=_error(exc.status_code, mensaje), headers=exc.headers)
