"""Adaptador Django de correlación (S3; DT-07). Usa el módulo puro de `nucleo_comun.observabilidad`."""
import time

from .observabilidad import acceso, contexto, normalizar


class CorrelacionMiddleware:
    """Fija el `request_id` antes de cualquier otra capa, ecoa la cabecera y deja la línea de acceso.

    Va primero en `MIDDLEWARE` para cubrir también respuestas de `SecurityMiddleware`, 404 y 500.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        identificador = normalizar(request.headers.get("X-Request-ID"))
        inicio = time.perf_counter()
        with contexto(identificador):
            try:
                respuesta = self.get_response(request)
            except Exception:
                acceso(request.method, request.path, 500, (time.perf_counter() - inicio) * 1000)
                raise
            respuesta["X-Request-ID"] = identificador
            acceso(request.method, request.path, respuesta.status_code, (time.perf_counter() - inicio) * 1000)
            return respuesta
