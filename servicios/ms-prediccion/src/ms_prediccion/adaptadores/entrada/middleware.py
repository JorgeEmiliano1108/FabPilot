# GENERADO por infra/scripts/generar-seguridad.py desde libs/observabilidad/. No editar a mano.
"""Adaptador ASGI de correlación (S3; DT-07). ASGI puro: no importa FastAPI ni Starlette."""
import time

from ..observabilidad import acceso, contexto, normalizar


class Correlacion:
    """Lee `X-Request-ID`, fija el contexto, ecoa la cabecera y deja la línea de acceso, también en 4xx/5xx."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            return await self.app(scope, receive, send)

        identificador = _de_cabeceras(scope.get("headers", ()))
        inicio = time.perf_counter()
        estado = 500

        async def enviar(mensaje):
            nonlocal estado
            if mensaje.get("type") == "http.response.start":
                estado = mensaje.get("status", 500)
                mensaje = dict(mensaje)
                mensaje["headers"] = [(k, v) for k, v in mensaje.get("headers", ()) if k.lower() != b"x-request-id"]
                mensaje["headers"].append((b"x-request-id", identificador.encode("ascii")))
            await send(mensaje)

        with contexto(identificador):
            try:
                await self.app(scope, receive, enviar)
            finally:
                acceso(scope.get("method", ""), scope.get("path", ""), estado, (time.perf_counter() - inicio) * 1000)


def _de_cabeceras(cabeceras) -> str:
    valores = [v for k, v in cabeceras if k.lower() == b"x-request-id"]
    if len(valores) == 1:
        try:
            return normalizar(valores[0].decode("ascii"))
        except UnicodeDecodeError:
            pass
    return normalizar(None)
