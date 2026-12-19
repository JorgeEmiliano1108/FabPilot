import hmac
import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from ...formato import FechaUTC
from .seguridad import RESPUESTAS_DE_ERROR, problema, CuentaDeServicio, registrar_denegacion

registro = logging.getLogger(__name__)
CUENTAS_QUE_CONSULTAN = {"SA-02"}  # T-02 la usa AG-03 (Matriz §6.3); SA-02 solo lee

# /salud es operativa y pública: fuera del router que declara RESPUESTAS_DE_ERROR (no usa token ni cuerpo).
router_publico = APIRouter(prefix="/v1")


@router_publico.get("/salud")
def salud():
    return {"estado": "ok"}


class RiesgoSalida(BaseModel):
    valor: float
    umbral: float
    calculado_en: FechaUTC
    sin_evidencia: bool = False


def crear_router(consultar_riesgo, verificar_servicio, disparar_lote=None, clave_de_lote: str | None = None) -> APIRouter:
    router = APIRouter(prefix="/v1", responses=RESPUESTAS_DE_ERROR)  # errores RFC 9457 (ADR 0016)

    @router.post("/lote", tags=["riesgo"], summary="Disparar la evaluación (solo el temporizador interno)")
    def lote(request: Request):
        # El endpoint no se publica en C-02: la defensa en profundidad exige además una clave compartida.
        if disparar_lote is None or not clave_de_lote:
            raise HTTPException(503, "El disparo del lote no está configurado.")
        recibida = request.headers.get("X-Lote-Clave", "")
        if not hmac.compare_digest(recibida, clave_de_lote):
            registrar_denegacion(request, HTTPException(401, "No autorizado."))
            raise HTTPException(401, "No autorizado.")
        resultados = disparar_lote()
        return {"evaluaciones": [r.model_dump(mode="json") for r in resultados]}

    @router.get("/riesgo", response_model=RiesgoSalida, tags=["riesgo"],
                responses={404: {**RESPUESTAS_DE_ERROR[403], "description": "Not Found"}})  # DT-30: el 404 sin puntaje estaba sin declarar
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
        return problema(exc.status_code, str(exc.detail), cabeceras=getattr(exc, "headers", None))
    return m


def manejador_de_validacion():
    """422 sin repetir lo recibido (ADR 0016, H-64): el detalle no incluye el cuerpo."""
    async def m(_request, exc: RequestValidationError):
        campos = sorted({".".join(str(p) for p in e["loc"][1:]) or str(e["loc"][0]) for e in exc.errors()})
        return problema(422, "La solicitud no cumple el esquema.", campos=campos)
    return m


def manejador_generico():
    async def m(_r, exc: Exception):
        registro.exception("Error no controlado", exc_info=exc)
        return problema(500, "Ocurrió un error. Inténtalo de nuevo.")
    return m
