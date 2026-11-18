# GENERADO por infra/scripts/generar-seguridad.py desde libs/observabilidad/. No editar a mano.
"""Correlación y registro JSON (S3; DT-07, DT-82; A09:2025).

Módulo profundo: el llamador solo usa `contexto`, `evento` y `acceso`. Detrás quedan la validación del `X-Request-ID`, la
generación de uno nuevo, el `ContextVar`, el escape JSON, la protección de los campos del envelope y el recorte de datos.
"""
import json
import logging
import re
import sys
import uuid
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone

PATRON_ID = re.compile(r"^[A-Za-z0-9-]{8,64}$")
MAXIMO_RUTA = 512
MAXIMO_METODO = 16
RESERVADOS = frozenset({"ts", "nivel", "logger", "request_id"})

_actual = ContextVar("fabpilot_request_id", default=None)
seguridad = logging.getLogger("seguridad")
acceso_log = logging.getLogger("acceso")


def normalizar(valor) -> str:
    """Un ID válido se conserva; cualquier otra cosa (None, saltos, comillas, longitud) se sustituye por 32 hex."""
    if isinstance(valor, str) and PATRON_ID.fullmatch(valor):
        return valor
    return uuid.uuid4().hex


@contextmanager
def contexto(valor: str):
    """Fija el ID durante la petición. Al salir restaura el anterior, también si hay excepción."""
    token = _actual.set(valor)
    try:
        yield valor
    finally:
        _actual.reset(token)


def actual():
    return _actual.get()


def cabecera_saliente() -> dict:
    """Cabecera para llamadas internas; vacía fuera de una petición."""
    identificador = actual()
    return {"X-Request-ID": identificador} if identificador else {}


def sanear_identificador(valor, maximo: int = 40):
    """Dato de cliente que va a un log (`kid`): solo letras, dígitos, punto, guion, dos puntos y guion bajo."""
    if valor is None:
        return None
    return re.sub(r"[^A-Za-z0-9_.:-]", "_", str(valor))[:maximo]


class FormatoJson(logging.Formatter):
    """Una línea JSON por registro. `json.dumps` escapa saltos y comillas; los campos reservados no se pueden pisar."""

    def format(self, registro):
        datos = {
            "ts": datetime.fromtimestamp(registro.created, timezone.utc).isoformat(),
            "nivel": registro.levelname,
            "logger": registro.name,
        }
        identificador = getattr(registro, "request_id", None) or actual()
        if identificador:
            datos["request_id"] = identificador
        campos = getattr(registro, "campos", None)
        if campos:
            datos.update({k: v for k, v in campos.items() if k not in RESERVADOS})
        else:
            datos["mensaje"] = registro.getMessage()
        if registro.exc_info:
            datos["excepcion"] = self.formatException(registro.exc_info)
        return json.dumps(datos, ensure_ascii=False, default=str)


def evento(nombre: str, nivel: int = logging.WARNING, **campos) -> None:
    seguridad.log(nivel, nombre, extra={"campos": {"evento": nombre, **campos}, "request_id": actual()})


def marcar(excepcion, nombre: str, **campos):
    """Da nombre y campos al evento que el manejador de errores registrará para esta excepción. Devuelve la misma excepción."""
    excepcion.evento_de_seguridad = (nombre, campos)
    return excepcion


def acceso(metodo, ruta, estado, duracion_ms) -> None:
    """Una línea INFO por petición. Sin query, cuerpo, correo, token ni IP."""
    campos = {
        "evento": "acceso",
        "metodo": str(metodo)[:MAXIMO_METODO],
        "ruta": str(ruta)[:MAXIMO_RUTA],
        "estado": int(estado),
        "duracion_ms": round(float(duracion_ms), 3),
    }
    acceso_log.log(logging.INFO, "acceso", extra={"campos": campos, "request_id": actual()})


def configurar_registro() -> None:
    """Configura el envelope en los servicios. Aditivo e idempotente: no borra handlers de pytest ni de uvicorn."""
    raiz = logging.getLogger()
    if not any(isinstance(h.formatter, FormatoJson) for h in raiz.handlers):
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(FormatoJson())
        raiz.addHandler(handler)
    logging.getLogger("seguridad").setLevel(logging.INFO)
    logging.getLogger("acceso").setLevel(logging.INFO)
    logging.getLogger("uvicorn.access").disabled = True
    for nombre in ("uvicorn", "uvicorn.error"):
        logger = logging.getLogger(nombre)
        logger.handlers = []
        logger.propagate = True
        logger.setLevel(logging.INFO)
