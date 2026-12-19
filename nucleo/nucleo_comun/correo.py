"""Correo normalizado y su huella. Un solo lugar para el bloqueo por intentos (clave de la fila) y para el registro de eventos de seguridad
(huella), de modo que la misma persona se identifique igual en los dos sin escribir nunca su correo (A09:2025)."""
import hashlib


def normalizar(correo: object) -> str:
    return str(correo or "").strip().lower()[:254]


def clave(correo: object) -> str:
    return hashlib.sha256(normalizar(correo).encode()).hexdigest()


def huella(correo: object) -> str:
    """Los 12 primeros caracteres de la clave: bastan para correlacionar eventos y no revelan el correo."""
    return clave(correo)[:12]
