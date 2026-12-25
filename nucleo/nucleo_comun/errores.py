"""Errores genéricos al cliente en RFC 9457 (ADR 0016, DT-22); el detalle solo va a los logs (A10:2025).

Nunca códigos internos ni trazas: `detail` guía al cliente para corregir. `campos` y `errores`
son miembros de extensión del problema, no un objeto de error distinto.
"""
import logging
from collections.abc import Mapping
from http import HTTPStatus
from typing import Any

from django.db import IntegrityError
from drf_spectacular.openapi import AutoSchema
from drf_spectacular.utils import OpenApiResponse
from rest_framework import serializers
from rest_framework.exceptions import APIException
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import exception_handler, set_rollback

from . import registro as seguridad

registro = logging.getLogger(__name__)
TIPO_DE_MEDIO = "application/problem+json"


class Conflicto(APIException):
    """409: la operación choca con el estado actual del recurso (por ejemplo, un borrador que ya se decidió)."""

    status_code = 409
    default_detail = "La operación entra en conflicto con el estado actual del recurso."
    default_code = "conflicto"


class SolicitudInvalida(APIException):
    """422: la petición no cumple el esquema. El detalle guía al cliente y no repite el cuerpo recibido."""

    status_code = 422
    default_detail = "La solicitud no cumple el esquema de la API."
    default_code = "solicitud_invalida"

    def __init__(self, detail: Any = None, campos: Any = None) -> None:
        super().__init__(detail)
        self.campos = campos


class ServicioNoDisponible(APIException):
    """503: una integración externa no está configurada o no responde. El detalle nunca describe la configuración."""

    status_code = 503
    default_detail = "El servicio no está disponible ahora. Inténtalo de nuevo más tarde."
    default_code = "servicio_no_disponible"


def cuerpo_de(request: Request) -> Mapping[str, Any]:
    """El cuerpo de la petición como objeto. Una lista, un número o una cadena JSON no tienen `.get`: son una solicitud inválida (422), no un 500."""
    datos = request.data
    if not isinstance(datos, Mapping):
        raise SolicitudInvalida("El cuerpo debe ser un objeto.")
    return datos


NOMBRE_POR_ESTADO = {401: "solicitud_denegada", 403: "solicitud_denegada", 429: "limite_de_ritmo"}


def problema(estado: int, detail: str, **extensiones: Any) -> dict[str, Any]:
    """Cuerpo del problema RFC 9457. `type` vacío se asume `about:blank`; no se define `instance`."""
    return {"type": "about:blank", "title": HTTPStatus(estado).phrase, "status": estado, "detail": detail,
            **{k: v for k, v in extensiones.items() if v}}


def _registrar_denegacion(estado: int, exc: Exception, peticion: Request | None) -> None:
    """Una línea por cada 401, 403 o 429 (A09:2025). `exc.evento_de_seguridad`, si existe, trae el nombre y los campos específicos."""
    if estado not in NOMBRE_POR_ESTADO or peticion is None:
        return
    nombre, campos = getattr(exc, "evento_de_seguridad", (NOMBRE_POR_ESTADO[estado], {}))
    usuario = peticion.user if peticion.user.is_authenticated else None
    comunes = {"estado": estado, "metodo": peticion.method, "ruta": peticion.path, "ip": seguridad.ip_de(peticion),
               "usuario": getattr(usuario, "pk", None), "rol": getattr(usuario, "rol", None), "cuenta": getattr(usuario, "cuenta", None)}
    seguridad.evento(nombre, **{k: v for k, v in comunes.items() if v is not None}, **campos)


def _rutas(datos: Any, prefijo: str = "") -> list[str]:
    """Rutas de campo de lo que devolvió DRF, aplanadas y sin mensajes del validador (H-08).

    Un dict anida por campo; una lista de dicts (serializador many) no aporta índice; una
    lista de cadenas en la raíz son directamente nombres de campo.
    """
    if isinstance(datos, dict):
        rutas = []
        for clave, valor in datos.items():
            if str(clave).isdigit():  # índice de un serializador many: no es un campo
                rutas.extend(_rutas(valor, prefijo))
                continue
            ruta = f"{prefijo}{clave}"
            if isinstance(valor, dict) or (isinstance(valor, list) and any(isinstance(v, dict) for v in valor)):
                rutas.extend(_rutas(valor, f"{ruta}."))
            else:
                rutas.append(ruta)
        return rutas
    if isinstance(datos, list):
        if not prefijo and datos and all(isinstance(v, str) for v in datos):
            return list(datos)
        return [r for valor in datos if isinstance(valor, (dict, list)) for r in _rutas(valor, prefijo)]
    return [prefijo.rstrip(".")] if prefijo else []


def _campos(datos: Any) -> dict[str, list[Any]] | None:
    """`campos` es siempre un objeto `{ruta: []}`: una sola forma, sin mensajes (ADR 0016, H-08)."""
    return {ruta: [] for ruta in _rutas(datos)} if datos else None


def _del_error(exc: Exception, datos: Any) -> tuple[str, dict[str, list[Any]] | None]:
    """(detail, campos) desde lo que devolvió DRF. Un error de campo no se convierte en texto crudo."""
    if isinstance(datos, dict) and "detail" in datos:
        resto = {k: v for k, v in datos.items() if k != "detail"}
        return str(datos["detail"]), _campos(resto or getattr(exc, "campos", None))
    if isinstance(datos, (dict, list)) and datos:
        return "La solicitud no es válida.", _campos(datos)
    return str(datos), _campos(getattr(exc, "campos", None))


def _es_repetido(exc: Exception) -> bool:
    """Violación de unicidad de PostgreSQL (23505). Otra falta de integridad es un defecto nuestro y sigue siendo 500."""
    return isinstance(exc, IntegrityError) and getattr(exc.__cause__, "sqlstate", None) == "23505"


def manejador(exc: Exception, contexto: dict[str, Any]) -> Response:
    if _es_repetido(exc):
        set_rollback()
        exc = Conflicto("Ya existe un registro con esos datos. Revisa el nombre o el número de serie.")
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


class ProblemaSerializador(serializers.Serializer[Any]):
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

    def get_operation(self, *args: Any, **kwargs: Any) -> dict[str, Any] | None:
        operacion = super().get_operation(*args, **kwargs)
        if not operacion:
            return operacion
        respuestas = operacion.setdefault("responses", {})
        # Solo las operaciones que autentican pueden responder 401/403: /salud y el webhook (firma, no
        # usuario) son públicas. Una vista sin clases de permiso es una función de Django sin DRF: pública.
        permisos = getattr(self.view, "permission_classes", None)
        es_drf = permisos is not None or hasattr(self.view, "authentication_classes")
        publica = not es_drf or not permisos or all(issubclass(p, AllowAny) for p in permisos)
        estados = {"500"} if publica else {"401", "403", "500"}
        ruta = args[0] if args else ""
        if "{" in ruta:
            estados.add("404")
        if "requestBody" in operacion:
            estados.add("400")  # validación de DRF; el 422 propio se declara en su vista
        estados |= {e for e in respuestas if e[:1] in {"4", "5"}}
        for estado in sorted(estados):
            actual = respuestas.get(estado) or {}
            if "content" in actual:
                continue
            descripcion = actual.get("description") or HTTPStatus(int(estado)).phrase
            # `_get_response_for_code` es API privada de drf-spectacular sin anotaciones: no hay forma pública de dar el tipo de medio.
            respuestas[estado] = self._get_response_for_code(  # type: ignore[no-untyped-call]
                OpenApiResponse(response=ProblemaSerializador, description=descripcion),
                estado, media_types=[TIPO_DE_MEDIO])
        return operacion
