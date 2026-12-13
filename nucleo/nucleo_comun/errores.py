"""Errores genéricos al cliente en RFC 9457 (ADR 0016, DT-22); el detalle solo va a los logs (A10:2025).

Nunca códigos internos ni trazas: `detail` guía al cliente para corregir. `campos` y `errores`
son miembros de extensión del problema, no un objeto de error distinto.
"""
import logging
from http import HTTPStatus

from drf_spectacular.openapi import AutoSchema, OpenApiResponse
from rest_framework import serializers
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import exception_handler

from . import registro as seguridad

registro = logging.getLogger(__name__)
TIPO_DE_MEDIO = "application/problem+json"


class Conflicto(APIException):
    """409: la operación choca con el estado actual del recurso (por ejemplo, un borrador que ya se decidió)."""

    status_code = 409
    default_detail = "La operación entra en conflicto con el estado actual del recurso."
    default_code = "conflicto"


NOMBRE_POR_ESTADO = {401: "solicitud_denegada", 403: "solicitud_denegada", 429: "limite_de_ritmo"}


def problema(estado: int, detail: str, **extensiones) -> dict:
    """Cuerpo del problema RFC 9457. `type` vacío se asume `about:blank`; no se define `instance`."""
    return {"type": "about:blank", "title": HTTPStatus(estado).phrase, "status": estado, "detail": detail,
            **{k: v for k, v in extensiones.items() if v}}


def _registrar_denegacion(estado, exc, peticion):
    """Una línea por cada 401, 403 o 429 (A09:2025). `exc.evento_de_seguridad`, si existe, trae el nombre y los campos específicos."""
    if estado not in NOMBRE_POR_ESTADO or peticion is None:
        return
    nombre, campos = getattr(exc, "evento_de_seguridad", (NOMBRE_POR_ESTADO[estado], {}))
    usuario = peticion.user if peticion.user.is_authenticated else None
    comunes = {"estado": estado, "metodo": peticion.method, "ruta": peticion.path, "ip": seguridad.ip_de(peticion),
               "usuario": getattr(usuario, "pk", None), "rol": getattr(usuario, "rol", None), "cuenta": getattr(usuario, "cuenta", None)}
    seguridad.evento(nombre, **{k: v for k, v in comunes.items() if v is not None}, **campos)


def _del_error(exc, datos):
    """(detail, campos) desde lo que devolvió DRF. Un error de campo no se convierte en texto crudo."""
    if isinstance(datos, dict) and "detail" in datos:
        resto = {k: v for k, v in datos.items() if k != "detail"}
        return str(datos["detail"]), resto or getattr(exc, "campos", None)
    if isinstance(datos, (dict, list)) and datos:
        return "La solicitud no es válida.", datos
    return str(datos), getattr(exc, "campos", None)


def manejador(exc, contexto):
    respuesta = exception_handler(exc, contexto)
    if respuesta is not None:
        _registrar_denegacion(respuesta.status_code, exc, contexto.get("request"))
        detalle, campos = _del_error(exc, respuesta.data)
        respuesta.data = problema(respuesta.status_code, detalle, campos=campos,
                                  errores=getattr(exc, "errores", None))
        respuesta.content_type = TIPO_DE_MEDIO  # el renderer toma este atributo, no solo la cabecera
        return respuesta
    registro.exception("Error no controlado", exc_info=exc)
    return Response(problema(500, "Ocurrió un error. Inténtalo de nuevo."), status=500,
                    content_type=TIPO_DE_MEDIO)


class ProblemaSerializador(serializers.Serializer):
    """Solo para el contrato: lo que declara el RFC 9457 (ADR 0016)."""

    type = serializers.CharField()
    title = serializers.CharField()
    status = serializers.IntegerField()
    detail = serializers.CharField()
    campos = serializers.JSONField(required=False)


class EsquemaConProblemas(AutoSchema):
    """Declara el error RFC 9457 con su tipo de medio en las operaciones que pueden fallar (DT-22).

    drf-spectacular 0.30 no infiere errores de permisos personalizados: se añaden 401/403
    (autenticación y rol), 500 (el manejador global) y, cuando aplica, 404 de detalle y 422 de
    entrada. Los estados que la vista ya declara conservan su descripción pero ganan el cuerpo.
    """

    def get_operation(self, *args, **kwargs):
        operacion = super().get_operation(*args, **kwargs)
        if not operacion:
            return operacion
        respuestas = operacion.setdefault("responses", {})
        estados = {"401", "403", "500"}
        ruta = args[0] if args else ""
        if "{" in ruta:
            estados.add("404")
        if "requestBody" in operacion:
            estados.add("422")
        estados |= {e for e in respuestas if e[:1] in {"4", "5"}}
        for estado in sorted(estados):
            actual = respuestas.get(estado) or {}
            if "content" in actual:
                continue
            descripcion = actual.get("description") or HTTPStatus(int(estado)).phrase
            respuestas[estado] = self._get_response_for_code(
                OpenApiResponse(response=ProblemaSerializador, description=descripcion),
                estado, media_types=[TIPO_DE_MEDIO])
        return operacion
