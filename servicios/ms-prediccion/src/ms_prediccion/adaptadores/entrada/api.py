import logging
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from .seguridad import CuentaDeServicio, registrar_denegacion

registro = logging.getLogger(__name__)
CUENTAS_QUE_CONSULTAN = {"SA-02"}  # T-02 la usa AG-03 (Matriz §6.3); SA-02 solo lee


class RiesgoSalida(BaseModel):
    valor: float
    umbral: float
    calculado_en: datetime
    sin_evidencia: bool = False


def crear_router(consultar_riesgo, verificar_servicio) -> APIRouter:
    router = APIRouter(prefix="/v1")

    @router.get("/salud")
    def salud():
        return {"estado": "ok"}

    @router.get("/riesgo", response_model=RiesgoSalida, tags=["riesgo"])
    def riesgo(cuenta: Annotated[CuentaDeServicio, Depends(verificar_servicio)], pyme_id: int, maquina_id: int):
        if cuenta.cuenta not in CUENTAS_QUE_CONSULTAN or "riesgo:leer" not in cuenta.alcances or cuenta.pyme_id != pyme_id:
            raise HTTPException(403, "No tienes permiso para consultar este riesgo.")
        puntaje = consultar_riesgo(pyme_id, maquina_id)
        if puntaje is None:
            raise HTTPException(404, "Esa máquina aún no tiene un puntaje calculado.")
        return RiesgoSalida(valor=puntaje.valor, umbral=puntaje.umbral, calculado_en=puntaje.calculado_en,
                            sin_evidencia=puntaje.sin_evidencia)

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
