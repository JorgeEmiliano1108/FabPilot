# GENERADO por infra/scripts/generar-seguridad.py desde libs/seguridad_servicio/. No editar a mano.
"""Identificador de solicitud extremo a extremo (DT-07, A09:2025).

Un mismo valor recorre la app, el proxy, el núcleo y los servicios, y aparece en
cada línea de registro. Lo envía el cliente o se genera aquí; nunca se fía de un
valor más largo que 64 caracteres para no falsificar otras líneas de log.
"""
import contextvars
import uuid

from fastapi import Request

LIMITE = 64
_solicitud = contextvars.ContextVar("solicitud_fabpilot", default=None)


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
    try:
        respuesta = await call_next(request)
    finally:
        _solicitud.reset(token)
    respuesta.headers["X-Request-ID"] = valor
    return respuesta
