"""Texto del Asistente de IA listo para mostrar (LLM05, A05:2025).

Interfaz pequeña: `sanear_para_mostrar(texto)`. Toda la complejidad queda aquí para
que cada consumidor (Diagnóstico, informe, bandeja) reciba texto plano, sin
enlaces, etiquetas ni saltos que puedan interpretarse como instrucciones.
"""
import re

_MAX_CARACTERES = 300
_ENLACE = re.compile(r"\[[^\]]*\]\([^)]*\)")
_ETIQUETA = re.compile(r"<[^>]*>")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")


def sanear_para_mostrar(texto: str | None) -> str | None:
    """Devuelve el mismo mensaje en texto plano; `None` sigue siendo `None`.

    Quita enlaces y etiquetas, convierte saltos y caracteres de control en
    espacios y deja como máximo 300 caracteres.
    """
    if texto is None:
        return None
    limpio = _ENLACE.sub("", texto)
    limpio = _ETIQUETA.sub("", limpio)
    limpio = _CONTROL.sub(" ", limpio)
    return " ".join(limpio.split())[:_MAX_CARACTERES]
