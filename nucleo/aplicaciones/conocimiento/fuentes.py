"""Validación pura de una fuente web (ADR 0050).

Un host solo entra si está en la allowlist. Se rechazan credenciales, puertos no
estándar, consultas y fragmentos: son superficie de SSRF y de fuga de secretos.
Esta función se usa al encolar y de nuevo en el worker (defensa en profundidad).
"""
from urllib.parse import urlparse


def url_aceptable(url: str, hosts_permitidos: set[str]) -> tuple[bool, str]:
    try:
        partes = urlparse(url)
    except ValueError:
        return False, "url_invalida"
    if partes.scheme != "https":
        return False, "esquema_no_permitido"
    if partes.username or partes.password:
        return False, "credenciales_no_permitidas"
    host = (partes.hostname or "").lower()
    if host not in {h.lower() for h in hosts_permitidos}:
        return False, "host_no_permitido"
    if partes.port not in (None, 443):
        return False, "puerto_no_permitido"
    if partes.query or partes.fragment:
        return False, "consulta_no_permitida"
    if not partes.path.startswith("/"):
        return False, "url_invalida"
    return True, ""


def hosts_permitidos() -> set[str]:
    """La allowlist de producción nace vacía (ADR 0050)."""
    from nucleo_comun.entorno import leer

    return {h.strip().lower() for h in leer("MANUALES_HOSTS_PERMITIDOS", "").split(",") if h.strip()}
