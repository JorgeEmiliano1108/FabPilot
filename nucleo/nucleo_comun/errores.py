"""Errores genéricos al cliente; el detalle solo va a los logs (A10:2025). Nunca códigos internos ni trazas."""
import logging

from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import exception_handler

from . import registro as seguridad

registro = logging.getLogger(__name__)


class Conflicto(APIException):
    """409: la operación choca con el estado actual del recurso (por ejemplo, un borrador que ya se decidió)."""

    status_code = 409
    default_detail = "La operación entra en conflicto con el estado actual del recurso."
    default_code = "conflicto"


NOMBRE_POR_ESTADO = {401: "solicitud_denegada", 403: "solicitud_denegada", 429: "limite_de_ritmo"}


def _registrar_denegacion(estado, exc, peticion):
    """Una línea por cada 401, 403 o 429 (A09:2025). `exc.evento_de_seguridad`, si existe, trae el nombre y los campos específicos."""
    if estado not in NOMBRE_POR_ESTADO or peticion is None:
        return
    nombre, campos = getattr(exc, "evento_de_seguridad", (NOMBRE_POR_ESTADO[estado], {}))
    usuario = peticion.user if peticion.user.is_authenticated else None
    comunes = {"estado": estado, "metodo": peticion.method, "ruta": peticion.path, "ip": seguridad.ip_de(peticion),
               "usuario": getattr(usuario, "pk", None), "rol": getattr(usuario, "rol", None), "cuenta": getattr(usuario, "cuenta", None)}
    seguridad.evento(nombre, **{k: v for k, v in comunes.items() if v is not None}, **campos)


def manejador(exc, contexto):
    respuesta = exception_handler(exc, contexto)
    if respuesta is not None:
        _registrar_denegacion(respuesta.status_code, exc, contexto.get("request"))
        detalle = respuesta.data.get("detail") if isinstance(respuesta.data, dict) else None
        if detalle is not None:
            respuesta.data = {"detalle": str(detalle)}
            if hasattr(exc, "errores"):                       # lista de errores por fila que la excepción quiera entregar (importación, RF-18)
                respuesta.data["errores"] = exc.errores
        return respuesta
    registro.exception("Error no controlado", exc_info=exc)
    return Response({"detalle": "Ocurrió un error. Inténtalo de nuevo."}, status=500)
