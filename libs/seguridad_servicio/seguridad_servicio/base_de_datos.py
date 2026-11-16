"""DSN de PostgreSQL desde variables de entorno; el secreto llega como archivo (VAR_FILE, Podman secret)."""
from .config import leer

USUARIO_POR_DEFECTO = "<<usuario>>"
HOST_POR_DEFECTO = "<<host>>"
NOMBRE_POR_DEFECTO = "<<nombre>>"


def url_base_de_datos() -> str:
    usuario = leer("DB_USER", USUARIO_POR_DEFECTO)
    return f"postgresql+psycopg://{usuario}:{leer('DB_PASSWORD', obligatorio=True)}@{leer('DB_HOST', HOST_POR_DEFECTO)}:{leer('DB_PORT', '5432')}/{leer('DB_NAME', NOMBRE_POR_DEFECTO)}"
