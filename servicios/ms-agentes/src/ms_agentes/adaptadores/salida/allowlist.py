"""DT-47 / ADR 0009: C-04 es el único contenedor con red de salida, y solo puede
hablar con el host de NVIDIA NIM. No se aceptan URLs que lleguen como dato (API7:2023).
"""
from urllib.parse import urlparse

HOSTS_PERMITIDOS = frozenset({"integrate.api.nvidia.com"})


def url_permitida(url: str) -> bool:
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    return parsed.scheme == "https" and (parsed.hostname or "").lower() in HOSTS_PERMITIDOS
