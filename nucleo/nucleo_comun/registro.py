"""Registro de eventos de seguridad (A09:2025, DT-54). Un evento es una línea JSON en el logger `seguridad`.

Los 401, 403 y 429 los registra una sola vez el manejador de errores (`errores.manejador`); los puntos que saben más (acceso fallido, bloqueo,
refresh reutilizado, token de servicio) solo le ponen nombre y campos con `marcar`. Nunca se escribe un correo, una contraseña ni un token:
el correo va como huella (`correo.huella`)."""
import json
import logging
from datetime import datetime, timezone
from typing import Any, TypeVar

from rest_framework.request import Request
from rest_framework.throttling import BaseThrottle

from .correlacion import campo_de_correlacion

seguridad = logging.getLogger("seguridad")
_E = TypeVar("_E", bound=BaseException)


class FormatoJson(logging.Formatter):
    """Una línea JSON por registro. `json.dumps` escapa saltos de línea y comillas, así un dato del cliente no puede falsificar otra línea."""

    def format(self, registro: logging.LogRecord) -> str:
        datos: dict[str, Any] = {"ts": datetime.fromtimestamp(registro.created, timezone.utc).isoformat(), "nivel": registro.levelname, "logger": registro.name}
        datos.update(campo_de_correlacion())  # toda línea, también la del framework, lleva el ID de la solicitud (DT-82)
        datos.update(getattr(registro, "campos", None) or {"mensaje": registro.getMessage()})
        if registro.exc_info:
            datos["excepcion"] = self.formatException(registro.exc_info)
        return json.dumps(datos, ensure_ascii=False, default=str)


def evento(nombre: str, nivel: int = logging.WARNING, /, **campos: Any) -> None:
    seguridad.log(nivel, nombre, extra={"campos": {"evento": nombre, **campo_de_correlacion(), **campos}})


def marcar(excepcion: _E, nombre: str, **campos: Any) -> _E:
    """Da nombre y campos al evento que el manejador de errores registrará para esta excepción. Devuelve la misma excepción."""
    setattr(excepcion, "evento_de_seguridad", (nombre, campos))
    return excepcion


def ip_de(peticion: Request) -> str:
    """La IP del cliente según NUM_PROXIES (detrás de C-02, que sobrescribe X-Forwarded-For)."""
    return BaseThrottle().get_ident(peticion)
