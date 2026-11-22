"""Registro de eventos de seguridad (A09:2025, DT-54, DT-82).

El envelope y el `request_id` viven en `nucleo_comun.observabilidad` (generado desde `libs/observabilidad/`). Aquí queda solo lo
que es del núcleo: la IP del cliente según el proxy y la reexportación de `evento`, `marcar` y `FormatoJson` para no romper a
quien ya los importaba desde este módulo.
"""
from rest_framework.throttling import BaseThrottle

from .observabilidad import FormatoJson, evento, marcar, sanear_identificador

__all__ = ["FormatoJson", "evento", "marcar", "sanear_identificador", "ip_de"]


def ip_de(peticion) -> str:
    """La IP del cliente según NUM_PROXIES (detrás de C-02, que sobrescribe X-Forwarded-For)."""
    return BaseThrottle().get_ident(peticion)
