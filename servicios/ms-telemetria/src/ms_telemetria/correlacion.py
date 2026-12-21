# GENERADO por infra/scripts/generar-seguridad.py desde libs/seguridad_servicio/. No editar a mano.
"""Identificador de solicitud extremo a extremo (DT-07, A09:2025).

Un mismo valor recorre la app, el proxy, el núcleo y los servicios, y aparece en
cada línea de registro. Lo envía el cliente o se genera aquí; nunca se fía de un
valor más largo que 64 caracteres para no falsificar otras líneas de log.
"""
import contextvars
import json
import logging
import sys
import time
import uuid
from datetime import datetime, timezone

from fastapi import Request

LIMITE = 64
_solicitud = contextvars.ContextVar("solicitud_fabpilot", default=None)

# La línea de acceso sustituye a la de uvicorn (que no es JSON ni lleva el ID): mismo sobre que el registro de seguridad (DT-82).
acceso = logging.getLogger("acceso")
acceso.setLevel(logging.INFO)
acceso.propagate = False
if not acceso.handlers:
    _salida = logging.StreamHandler(sys.stdout)
    _salida.setFormatter(logging.Formatter("%(message)s"))
    acceso.addHandler(_salida)


def _registrar_acceso(request: Request, estado: int, inicio: float) -> None:
    """Una línea JSON por petición. Solo la ruta: la consulta puede llevar datos del cliente y nunca se escribe."""
    datos = {"ts": datetime.now(timezone.utc).isoformat(), "nivel": "INFO", "logger": acceso.name, "evento": "acceso",
             "estado": estado, "metodo": request.method, "ruta": request.url.path,
             "ip": request.client.host if request.client else None,
             "duracion_ms": round((time.perf_counter() - inicio) * 1000, 1), **campo_de_correlacion()}
    acceso.info(json.dumps(datos, ensure_ascii=False, sort_keys=True))


def campo_de_correlacion() -> dict:
    """Campo que se añade a los eventos de seguridad, si hay solicitud en curso."""
    valor = _solicitud.get()
    return {"solicitud": valor} if valor else {}


def cabecera_de_correlacion() -> dict:
    """Cabecera para las llamadas internas, con el mismo identificador."""
    valor = _solicitud.get()
    return {"X-Request-ID": valor} if valor else {}


async def middleware_de_correlacion(request: Request, call_next):
    valor = (request.headers.get("x-request-id") or uuid.uuid4().hex)[:LIMITE]
    token = _solicitud.set(valor)
    inicio, estado = time.perf_counter(), 500  # si la petición revienta, la línea de acceso dice 500
    try:
        respuesta = await call_next(request)
        estado = respuesta.status_code
    finally:
        _registrar_acceso(request, estado, inicio)
        _solicitud.reset(token)
    respuesta.headers["X-Request-ID"] = valor
    return respuesta
