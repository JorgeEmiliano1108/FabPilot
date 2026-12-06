"""DSN de la base de riesgo (ADR 0055). El secreto llega como archivo (VAR_FILE, Podman secret)."""
from .config import leer

USUARIO_POR_DEFECTO = "svc_riesgo"
HOST_POR_DEFECTO = "postgres-riesgo"
NOMBRE_POR_DEFECTO = "riesgo"


def url_base_de_datos() -> str:
    usuario = leer("DB_USER", USUARIO_POR_DEFECTO)
    return (f"postgresql+psycopg://{usuario}:{leer('DB_PASSWORD', obligatorio=True)}"
            f"@{leer('DB_HOST', HOST_POR_DEFECTO)}:{leer('DB_PORT', '5432')}/{leer('DB_NAME', NOMBRE_POR_DEFECTO)}")
