import contextvars
import logging
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from starlette.exceptions import HTTPException as StarletteHTTPException

from ...dominio.modelos import ContextoDeAlerta
from .seguridad import CuentaDeServicio, registrar_denegacion

registro = logging.getLogger(__name__)
CUENTAS_QUE_INICIAN = {"SA-01"}  # Matriz §6.2: C-03 llama a C-04 para iniciar un diagnóstico


class SolicitudDeDiagnostico(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pyme_id: int
    maquina_id: int
    alerta_id: int


class SolicitudAceptada(BaseModel):
    """ADR 0048: la solicitud se acepta; el resultado llega después a C-03."""

    traza_id: str
    alerta_id: int
    estado: str = "en_proceso"


_LANZADOR = ThreadPoolExecutor(max_workers=4, thread_name_prefix="diagnostico")


def lanzar_en_segundo_plano(func) -> None:
    """Conserva el contexto de correlación al pasar el trabajo al hilo."""
    contexto = contextvars.copy_context()
    _LANZADOR.submit(contexto.run, func)


def crear_router(ejecutar, verificar_servicio, lanzar=None) -> APIRouter:
    lanzar = lanzar or lanzar_en_segundo_plano
    router = APIRouter(prefix="/v1")

    @router.get("/salud")
    def salud():
        return {"estado": "ok"}

    @router.post("/diagnosticos", response_model=SolicitudAceptada, status_code=status.HTTP_202_ACCEPTED, tags=["diagnostico"])
    def diagnosticar(cuerpo: SolicitudDeDiagnostico, cuenta: Annotated[CuentaDeServicio, Depends(verificar_servicio)]):
        # La PYME sale del token firmado por C-03; si el cuerpo dice otra, se rechaza (el modelo ni el cliente la eligen).
        if cuenta.cuenta not in CUENTAS_QUE_INICIAN or "diagnosticos:iniciar" not in cuenta.alcances or cuenta.pyme_id != cuerpo.pyme_id:
            raise HTTPException(403, "No tienes permiso para iniciar este diagnóstico.")
        traza_id = uuid.uuid4().hex
        contexto = ContextoDeAlerta(**cuerpo.model_dump())
        lanzar(lambda: ejecutar(contexto, traza_id))
        return SolicitudAceptada(traza_id=traza_id, alerta_id=cuerpo.alerta_id)

    return router


def manejador_de_http():
    async def m(request, exc: StarletteHTTPException):
        registrar_denegacion(request, exc)
        return JSONResponse({"detalle": str(exc.detail)}, status_code=exc.status_code, headers=getattr(exc, "headers", None))
    return m


def manejador_generico():
    async def m(_r, exc: Exception):
        registro.exception("Error no controlado", exc_info=exc)
        return JSONResponse({"detalle": "Ocurrió un error. Inténtalo de nuevo."}, status_code=500)
    return m
