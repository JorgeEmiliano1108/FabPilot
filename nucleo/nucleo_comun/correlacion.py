"""Identificador de solicitud extremo a extremo (DT-07, A09:2025).

El proxy lo pasa, el núcleo lo devuelve y los servicios lo reenvían. La misma
cadena aparece en cada evento de seguridad; se recorta a 64 caracteres para que
un dato del cliente no pueda falsificar otra línea de registro.
"""
import contextvars
import uuid
from collections.abc import Callable
from typing import Any

LIMITE = 64
_solicitud: contextvars.ContextVar[str | None] = contextvars.ContextVar("solicitud_fabpilot", default=None)


class CorrelacionMiddleware:
    def __init__(self, get_response: Callable[[Any], Any]) -> None:
        self.get_response = get_response

    def __call__(self, request: Any) -> Any:
        valor = (request.headers.get("X-Request-ID") or uuid.uuid4().hex)[:LIMITE]
        token = _solicitud.set(valor)
        try:
            respuesta = self.get_response(request)
        finally:
            _solicitud.reset(token)
        respuesta["X-Request-ID"] = valor
        return respuesta


def campo_de_correlacion() -> dict[str, str]:
    valor = _solicitud.get()
    return {"solicitud": valor} if valor else {}


def cabecera_de_correlacion() -> dict[str, str]:
    valor = _solicitud.get()
    return {"X-Request-ID": valor} if valor else {}
