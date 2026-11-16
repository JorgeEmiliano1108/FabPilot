# GENERADO por infra/scripts/generar-seguridad.py desde libs/seguridad_servicio/. No editar a mano.
"""DSN de PostgreSQL desde variables de entorno; el secreto llega como archivo (VAR_FILE, Podman secret)."""
from .config import leer

USUARIO_POR_DEFECTO = 'svc_telemetria'
HOST_POR_DEFECTO = 'postgres-telemetria'
NOMBRE_POR_DEFECTO = 'telemetria'


def url_base_de_datos() -> str:
    usuario = leer("DB_USER", USUARIO_POR_DEFECTO)
    return f"postgresql+psycopg://{usuario}:{leer('DB_PASSWORD', obligatorio=True)}@{leer('DB_HOST', HOST_POR_DEFECTO)}:{leer('DB_PORT', '5432')}/{leer('DB_NAME', NOMBRE_POR_DEFECTO)}"
