import contextvars
import json
import logging
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict
from starlette.exceptions import HTTPException as StarletteHTTPException

from ...dominio.modelos import ContextoDeAlerta, ContextoDeConversacion, DiagnosticoDeConversacion
from .seguridad import RESPUESTAS_DE_ERROR, problema, CuentaDeServicio, registrar_denegacion

registro = logging.getLogger(__name__)
trazas = logging.getLogger("trazas")
CUENTAS_QUE_INICIAN = {"SA-01"}  # Matriz §6.2: C-03 llama a C-04 para iniciar un diagnóstico


class SolicitudDeDiagnostico(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pyme_id: int
    maquina_id: int
    alerta_id: int


class SolicitudDeConversacion(BaseModel):
    """ADR 0052: el contexto lo fija C-03; el modelo nunca elige PYME ni Máquina."""
    model_config = ConfigDict(extra="forbid")
    pyme_id: int
    maquina_id: int
    alerta_id: int | None = None
    mantenimiento_id: int | None = None
    marca: str = ""
    modelo: str = ""
    historial: list[dict] = []
    pregunta: str
    contexto_estable: dict | None = None
    diagnostico: DiagnosticoDeConversacion | None = None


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


def crear_router(ejecutar, verificar_servicio, lanzar=None, responder=None, esta_habilitado=None) -> APIRouter:
    lanzar = lanzar or lanzar_en_segundo_plano
    esta_habilitado = esta_habilitado or (lambda: True)
    router = APIRouter(prefix="/v1", responses=RESPUESTAS_DE_ERROR)  # errores RFC 9457 (ADR 0016)

    def _interruptor(traza_id: str, ruta: str, pyme_id: int, maquina_id: int) -> None:
        """WP-06 / DT-44: apagar el grafo no borra la traza. Se registra antes de devolver el 503."""
        trazas.info(json.dumps({"evento": "agente_deshabilitado", "traza_id": traza_id, "ruta": ruta,
                                "pyme_id": pyme_id, "maquina_id": maquina_id}, ensure_ascii=False, sort_keys=True))
        raise HTTPException(503, "Los agentes están deshabilitados (estado: deshabilitado).")

    @router.post("/diagnosticos", response_model=SolicitudAceptada, status_code=status.HTTP_202_ACCEPTED, tags=["diagnostico"])
    def diagnosticar(cuerpo: SolicitudDeDiagnostico, cuenta: Annotated[CuentaDeServicio, Depends(verificar_servicio)]):
        # La PYME sale del token firmado por C-03; si el cuerpo dice otra, se rechaza (el modelo ni el cliente la eligen).
        if cuenta.cuenta not in CUENTAS_QUE_INICIAN or "diagnosticos:iniciar" not in cuenta.alcances or cuenta.pyme_id != cuerpo.pyme_id:
            raise HTTPException(403, "No tienes permiso para iniciar este diagnóstico.")
        traza_id = uuid.uuid4().hex
        if not esta_habilitado():
            _interruptor(traza_id, "/v1/diagnosticos", cuerpo.pyme_id, cuerpo.maquina_id)
        contexto = ContextoDeAlerta(**cuerpo.model_dump())
        lanzar(lambda: ejecutar(contexto, traza_id))
        return SolicitudAceptada(traza_id=traza_id, alerta_id=cuerpo.alerta_id)

    @router.post("/conversaciones", tags=["conversacion"])
    def conversar(cuerpo: SolicitudDeConversacion, cuenta: Annotated[CuentaDeServicio, Depends(verificar_servicio)]):
        if (cuenta.cuenta != "SA-02" or "conversacion:escribir" not in cuenta.alcances
                or cuenta.pyme_id != cuerpo.pyme_id):
            raise HTTPException(403, "No tienes permiso para conversar sobre esta PYME.")
        if responder is None:
            raise HTTPException(503, "La Conversación no está configurada en este despliegue.")
        traza_id = uuid.uuid4().hex
        if not esta_habilitado():
            _interruptor(traza_id, "/v1/conversaciones", cuerpo.pyme_id, cuerpo.maquina_id)
        respuesta = responder(ContextoDeConversacion(**cuerpo.model_dump()), traza_id)
        return {
            "estado": respuesta.estado.value, "respuesta": respuesta.respuesta,
            "citas": [c.model_dump() for c in respuesta.citas], "traza_id": respuesta.traza_id,
        }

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
