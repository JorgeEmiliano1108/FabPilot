"""Enmascarado de texto libre antes de persistirlo o mostrarlo (RNF-06, LLM02:2025).

Una sola implementación para los eventos del panel y para el registro de logs: nunca
se guardan correos, rutas internas ni cadenas con pinta de secreto.
"""
import re

CORREO = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
TELEFONO = re.compile(r"(?<!\d)(?:\+?52[\s-]?)?\d{2,3}[\s-]?\d{3,4}[\s-]?\d{4}(?!\d)")
RUTA_INTERNA = re.compile(r"/(?:api|v1|run|venvs)/[^\s]+")
SECRETO = re.compile(r"\b[A-Za-z0-9_-]{32,}\b")


def enmascarar(texto: str, maximo: int = 200) -> str:
    texto = CORREO.sub("[correo]", texto)
    texto = RUTA_INTERNA.sub("[ruta]", texto)
    return SECRETO.sub("[dato]", texto)[:maximo]
