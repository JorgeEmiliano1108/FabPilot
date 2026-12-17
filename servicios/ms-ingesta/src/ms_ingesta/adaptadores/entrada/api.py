"""API de C-11. Solo SA-06 con alcance `ingesta:extraer`; sin base de datos."""
import logging
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict
from starlette.exceptions import HTTPException as StarletteHTTPException

from ...arranque.config import claves_publicas, leer
from ...correlacion import middleware_de_correlacion
from ...dominio.errores import IngestaError
from ...dominio.extraer import extraer as extraer_markdown
from ..salida.descargador import DescargadorHttp
from .seguridad import RESPUESTAS_DE_ERROR, problema, CuentaDeServicio, registrar_denegacion, verificador_de_servicio

registro = logging.getLogger(__name__)

# /salud es operativa y pública: fuera del router que declara RESPUESTAS_DE_ERROR (no usa token ni cuerpo).
router_publico = APIRouter(prefix="/v1")


@router_publico.get("/salud")
def salud():
    return {"estado": "ok"}


class Solicitud(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: str
    marca: str
    modelo: str


def crear_router(verificar, descargador) -> APIRouter:
    router = APIRouter(prefix="/v1", responses=RESPUESTAS_DE_ERROR)  # errores RFC 9457 (ADR 0016)

    def exigir(cuenta: CuentaDeServicio) -> None:
        if cuenta.cuenta != "SA-06" or "ingesta:extraer" not in cuenta.alcances:
            raise HTTPException(403, "No tienes permiso para extraer knowledge.")

    @router.post("/extraer")
    def extraer(cuerpo: Solicitud, cuenta: Annotated[CuentaDeServicio, Depends(verificar)]):
        exigir(cuenta)
        try:
            datos, tipo = descargador.descargar(cuerpo.url)
            return extraer_markdown(datos, tipo, cuerpo.url, cuerpo.marca, cuerpo.modelo)
        except IngestaError as exc:
            registro.warning("ingesta_rechazada", extra={"codigo": exc.codigo})
            raise HTTPException(400, exc.codigo) from None

    return router


def crear_app(claves=None, descargador=None, permitidos=None) -> FastAPI:
    claves = claves if claves is not None else claves_publicas()
    if permitidos is None:
        permitidos = {h.strip().lower() for h in leer("URLS_PERMITIDAS", "").split(",") if h.strip()}
    descargador = descargador if descargador is not None else DescargadorHttp(permitidos)
    app = FastAPI(title="C-11 ms-ingesta", version="0.1.0", docs_url=None, redoc_url=None, openapi_url=None)
    app.middleware("http")(middleware_de_correlacion)
    app.include_router(router_publico)
    app.include_router(crear_router(verificador_de_servicio(claves, audiencia="ms-ingesta"), descargador))

    async def manejador_de_validacion(_request, exc: RequestValidationError):
        campos = sorted({".".join(str(p) for p in e["loc"][1:]) or str(e["loc"][0]) for e in exc.errors()})
        return problema(422, "La solicitud no cumple el esquema.", campos=campos)

    async def manejador(request, exc: StarletteHTTPException):
        registrar_denegacion(request, exc)
        return problema(exc.status_code, str(exc.detail), cabeceras=getattr(exc, "headers", None))

    async def generico(_request, exc: Exception):
        registro.exception("Error no controlado", exc_info=exc)
        return problema(500, "Ocurrió un error. Inténtalo de nuevo.")

    app.add_exception_handler(RequestValidationError, manejador_de_validacion)
    app.add_exception_handler(StarletteHTTPException, manejador)
    app.add_exception_handler(Exception, generico)
    return app
