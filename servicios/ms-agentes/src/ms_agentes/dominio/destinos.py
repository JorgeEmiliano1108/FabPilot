"""Lista fija de destinos de salida de C-04 (ADR 0009, DT-47).

El hostname se compara EXACTO (no por sufijo): `api.langsmith.com.atacante.com` no coincide con `api.langsmith.com`.
Un destino recibido como dato (inyección de instrucciones, LLM01) nunca puede elegir dónde se envían trazas.
"""
from urllib.parse import urlparse

from .errores import ErrorDeDominio

HOSTS_PERMITIDOS = frozenset({"api.langsmith.com", "proveedor-llm.interna", "ms-modelo"})


class DestinoNoPermitido(ErrorDeDominio):
    """El destino no está en la lista fija (API7:2023, SSRF)."""


def destino_permitido(url: str) -> bool:
    parsed = urlparse(str(url))
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise DestinoNoPermitido()
    if parsed.hostname not in HOSTS_PERMITIDOS:
        raise DestinoNoPermitido()
    return True


def verificar_destino_de_trazas(endpoint: str) -> bool:
    """Punto de aplicación en el arranque: valida el endpoint de LangSmith antes de construir el cliente."""
    return destino_permitido(endpoint)
