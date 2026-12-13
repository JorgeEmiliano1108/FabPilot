"""API de C-11. Solo SA-06 con alcance `ingesta:extraer`; sin base de datos."""
import logging
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from starlette.exceptions import HTTPException as StarletteHTTPException

from ...arranque.config import claves_publicas, leer
from ...dominio.errores import IngestaError
from ...dominio.extraer import extraer as extraer_markdown
from ..salida.descargador import DescargadorHttp
from .seguridad import RESPUESTAS_DE_ERROR, problema, CuentaDeServicio, verificador_de_servicio

registro = logging.getLogger(__name__)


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

    @router.get("/salud")
    def salud():
        return {"estado": "ok"}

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
    app.include_router(crear_router(verificador_de_servicio(claves, audiencia="ms-ingesta"), descargador))

    async def manejador(_request, exc: StarletteHTTPException):
        return problema(exc.status_code, str(exc.detail))
    app.add_exception_handler(HTTPException, manejador)
    return app
