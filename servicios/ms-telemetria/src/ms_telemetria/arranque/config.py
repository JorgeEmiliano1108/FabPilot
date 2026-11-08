"""Configuración por variables de entorno. Los secretos llegan como archivo (VAR_FILE, Podman secret)."""
import logging
import os
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


def leer(nombre: str, defecto: str | None = None, *, obligatorio: bool = False) -> str | None:
    ruta = os.environ.get(f"{nombre}_FILE")
    valor = Path(ruta).read_text().strip() if ruta else os.environ.get(nombre, defecto)
    if obligatorio and valor is None:
        raise RuntimeError(f"Falta la variable de entorno {nombre} (o {nombre}_FILE).")
    return valor

def exigir_modo_desarrollo(variable: str, clave: str) -> None:
    """DT-29 (A02:2025, A10:2025): los adaptadores de memoria pierden los datos al reiniciar y, en producción, fallarían en silencio
    (sin dispositivos, sin alertas, sin trazas). Solo arrancan con MODO=desarrollo, valor exacto; sin él, el servicio no arranca."""
    if leer("MODO") != "desarrollo":
        raise RuntimeError(f"{variable}={clave!r} solo se permite con MODO=desarrollo: los adaptadores de memoria no guardan nada y en producción "
                           "fallarían en silencio. Usa la clave de producción o, solo en desarrollo, define MODO=desarrollo.")
    logging.getLogger(__name__).warning("MODO=desarrollo con %s=%r: los datos no se guardan. No usar en producción.", variable, clave)


def url_base_de_datos() -> str:
    usuario = leer("DB_USER", "svc_telemetria")
    return f"postgresql+psycopg://{usuario}:{leer('DB_PASSWORD', obligatorio=True)}@{leer('DB_HOST', 'postgres-telemetria')}:{leer('DB_PORT', '5432')}/{leer('DB_NAME', 'telemetria')}"


def _cargar(nombre: str, cargar, tipo, que: str):
    """Analiza una clave PEM. Si no es Ed25519, el servicio no arranca; el error nunca muestra la clave."""
    pem = leer(nombre)
    if pem is None:
        return None
    try:
        clave = cargar(pem.encode())
    except (ValueError, TypeError):
        clave = None
    if not isinstance(clave, tipo):
        raise RuntimeError(f"{nombre} no es una clave {que} Ed25519.") from None
    return clave


def claves_publicas() -> dict[str, Ed25519PublicKey]:
    """D-07: pública de cada cuenta que puede llamar a C-06 (SA-01, SA-02, SA-03), en JWT_SA_0X_PUBLICA(_FILE). Ver ARQUITECTURA.md, I-10."""
    return {c: v for c in ("SA-01", "SA-02", "SA-03")
            if (v := _cargar(f"JWT_{c.replace('-', '_')}_PUBLICA", serialization.load_pem_public_key, Ed25519PublicKey, "pública"))}
