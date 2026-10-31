"""Configuración por variables de entorno. Los secretos llegan como archivo (VAR_FILE, Podman secret)."""
import os
from pathlib import Path


def leer(nombre: str, defecto: str | None = None, *, obligatorio: bool = False) -> str | None:
    ruta = os.environ.get(f"{nombre}_FILE")
    valor = Path(ruta).read_text().strip() if ruta else os.environ.get(nombre, defecto)
    if obligatorio and valor is None:
        raise RuntimeError(f"Falta la variable de entorno {nombre} (o {nombre}_FILE).")
    return valor


def url_base_de_datos() -> str:
    usuario = leer("DB_USER", "svc_telemetria")
    return f"postgresql+psycopg://{usuario}:{leer('DB_PASSWORD', obligatorio=True)}@{leer('DB_HOST', 'postgres-telemetria')}:{leer('DB_PORT', '5432')}/{leer('DB_NAME', 'telemetria')}"


def claves_de_servicio() -> dict[str, str]:
    """D-07: clave de cada cuenta que puede llamar a C-06 (SA-01, SA-02, SA-03). Ver ARQUITECTURA.md, I-10."""
    return {c: v for c in ("SA-01", "SA-02", "SA-03") if (v := leer(f"CLAVE_{c.replace('-', '_')}"))}
