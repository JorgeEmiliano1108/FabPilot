"""Rutas FastAPI de C-06. Solo traduce HTTP ↔ casos de uso (puertos de entrada)."""
import logging
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from ...dominio.errores import (
    ConsultaNoPermitida,
    DispositivoDesconocido,
    LecturaDemasiadoAntigua,
    LecturaEnConflicto,
    TokenDeOtroDispositivo,
)
from ...dominio.modelos import LecturaEntrante
from ...formato import FechaUTC
from .seguridad import RESPUESTAS_DE_ERROR, problema, CuentaDeServicio, exigir_token, registrar_denegacion, token_bearer

registro = logging.getLogger(__name__)
CUENTAS_QUE_LEEN = {"SA-01", "SA-02", "SA-03"}  # Matriz §6.2: Django, agentes (T-01) y predicción leen lecturas

# /salud es operativa y pública: fuera del router que declara RESPUESTAS_DE_ERROR (no usa token ni cuerpo).
router_publico = APIRouter(prefix="/v1")


@router_publico.get("/salud")
def salud():
    return {"estado": "ok"}


class LecturaRecibida(BaseModel):
    id: str


class LecturaSalida(BaseModel):
    id: str
    marca_de_tiempo: FechaUTC
    valores: dict[str, float]


class UltimaLecturaSalida(BaseModel):
    """Solo lo que C-03 necesita para decidir el Modo y mostrar la antigüedad: sin valores."""

    maquina_id: int
    marca_de_tiempo: FechaUTC


class MotivoSalida(BaseModel):
    motivo: str
    conteo: int


class CalidadSalida(BaseModel):
    """ND-03: aceptadas frente a rechazadas por Máquina. Cifras, sin semáforo."""

    maquina_id: int
    aceptadas: int
    rechazadas: int
    motivos: list[MotivoSalida]


def crear_router(recibir, consultar, resumir_calidad, verificar_servicio) -> APIRouter:
    router = APIRouter(prefix="/v1", responses=RESPUESTAS_DE_ERROR)  # errores RFC 9457 (ADR 0016)

    @router.post("/ingesta/lecturas", status_code=201, response_model=LecturaRecibida, tags=["ingesta"],
                 responses={409: {"description": "Ya hay una lectura de ese instante con otros valores."}})
    def ingerir(lectura: LecturaEntrante, token: Annotated[str, Depends(exigir_token)]):
        try:
            guardada = recibir(token, lectura)
        except DispositivoDesconocido:
            raise HTTPException(401, "Token de dispositivo no válido.", headers={"WWW-Authenticate": "Bearer"})
        except TokenDeOtroDispositivo:
            raise HTTPException(403, "Ese token no corresponde al dispositivo indicado.")
        except LecturaDemasiadoAntigua:
            raise HTTPException(422, "La lectura es más antigua de lo que se admite.")
        except LecturaEnConflicto:
            raise HTTPException(409, "Ya hay una lectura de esa máquina en ese instante con otros valores.")
        return LecturaRecibida(id=guardada.etiqueta)

    @router.get("/lecturas", response_model=list[LecturaSalida], tags=["consulta"])
    def lecturas(
        cuenta: Annotated[CuentaDeServicio, Depends(verificar_servicio)],
        pyme_id: int, maquina_id: int, desde: datetime, hasta: datetime,
        limite: Annotated[int, Query(ge=1, le=5000)] = 1000,
    ):
        # Privilegio mínimo: solo cuentas autorizadas, con el alcance, y solo para la PYME de su token.
        if cuenta.cuenta not in CUENTAS_QUE_LEEN or "lecturas:leer" not in cuenta.alcances or cuenta.pyme_id != pyme_id:
            raise HTTPException(403, "No tienes permiso para consultar estas lecturas.")
        try:
            return [LecturaSalida(id=item.etiqueta, marca_de_tiempo=item.marca_de_tiempo, valores=item.valores)
                    for item in consultar(pyme_id, maquina_id, desde, hasta, limite)]
        except ConsultaNoPermitida as e:
            raise HTTPException(422, str(e))

    @router.get("/lecturas/ultimas", response_model=list[UltimaLecturaSalida], tags=["consulta"])
    def ultimas_lecturas(
        cuenta: Annotated[CuentaDeServicio, Depends(verificar_servicio)], pyme_id: int,
    ):
        # Misma autorización que /lecturas: la última marca de tiempo también revela actividad de la PYME.
        if cuenta.cuenta not in CUENTAS_QUE_LEEN or "lecturas:leer" not in cuenta.alcances or cuenta.pyme_id != pyme_id:
            raise HTTPException(403, "No tienes permiso para consultar estas lecturas.")
        return [UltimaLecturaSalida(maquina_id=maquina_id, marca_de_tiempo=marca)
                for maquina_id, marca in consultar.ultimas(pyme_id)]

    @router.get("/rechazos/resumen", response_model=list[CalidadSalida], tags=["consulta"])
    def resumen_de_calidad(
        cuenta: Annotated[CuentaDeServicio, Depends(verificar_servicio)],
        pyme_id: int, desde: datetime, hasta: datetime,
    ):
        # Misma autorización que /lecturas: el agregado también revela actividad de la PYME.
        if cuenta.cuenta not in CUENTAS_QUE_LEEN or "lecturas:leer" not in cuenta.alcances or cuenta.pyme_id != pyme_id:
            raise HTTPException(403, "No tienes permiso para consultar estas lecturas.")
        try:
            return [CalidadSalida(maquina_id=x.maquina_id, aceptadas=x.aceptadas, rechazadas=x.rechazadas,
                                  motivos=[MotivoSalida(motivo=m.motivo, conteo=m.conteo) for m in x.motivos])
                    for x in resumir_calidad(pyme_id, desde, hasta)]
        except ConsultaNoPermitida as e:
            raise HTTPException(422, str(e))

    return router


def manejador_de_validacion(registrar_rechazo):
    """422 sin repetir lo recibido; deja registro del rechazo (RF-04)."""
    async def manejador(request: Request, exc: RequestValidationError):
        campos = sorted({".".join(str(p) for p in e["loc"][1:]) or str(e["loc"][0]) for e in exc.errors()})
        if request.url.path.endswith("/ingesta/lecturas"):
            registrar_rechazo(token_bearer(request), campos)
        return problema(422, "La solicitud no cumple el esquema.", campos=campos)
    return manejador


def manejador_de_http():
    """Mismo problema RFC 9457 que C-03 (ADR 0016). Sin trazas ni detalles internos (A10:2025)."""
    async def manejador(request: Request, exc: StarletteHTTPException):
        registrar_denegacion(request, exc)
        return problema(exc.status_code, str(exc.detail), cabeceras=getattr(exc, "headers", None))
    return manejador


def manejador_generico():
    async def manejador(_request: Request, exc: Exception):
        registro.exception("Error no controlado", exc_info=exc)
        return problema(500, "Ocurrió un error. Inténtalo de nuevo.")
    return manejador
