"""Errores genéricos al cliente; el detalle solo va a los logs (A10:2025). Nunca códigos internos ni trazas."""
import logging

from rest_framework.response import Response
from rest_framework.views import exception_handler

registro = logging.getLogger(__name__)


def manejador(exc, contexto):
    respuesta = exception_handler(exc, contexto)
    if respuesta is not None:
        detalle = respuesta.data.get("detail") if isinstance(respuesta.data, dict) else None
        if detalle is not None:
            respuesta.data = {"detalle": str(detalle)}
        return respuesta
    registro.exception("Error no controlado", exc_info=exc)
    return Response({"detalle": "Ocurrió un error. Inténtalo de nuevo."}, status=500)
