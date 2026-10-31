"""Enmascarado de datos personales ANTES de enviar trazas (RNF-06, LLM02). Solo IDs y datos técnicos salen de aquí."""
import re
from typing import Any

_CORREO = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# Con fronteras alfanuméricas: no debe tocar IDs como «3f87a5fb0123456789e4…» ni «L-2048112345».
_TELEFONO = re.compile(r"(?<![A-Za-z0-9-])(?:\+?52[\s-]?)?\d{3}[\s-]?\d{3}[\s-]?\d{4}(?![A-Za-z0-9])")


def enmascarar_texto(texto: str, nombres: frozenset[str] = frozenset()) -> str:
    """Correos y teléfonos siempre; nombres de personas conocidos (usuarios de la PYME) si se pasan."""
    texto = _CORREO.sub("[correo]", texto)
    texto = _TELEFONO.sub("[teléfono]", texto)
    for nombre in sorted(nombres, key=len, reverse=True):
        if nombre:
            texto = re.sub(re.escape(nombre), "[persona]", texto, flags=re.IGNORECASE)
    return texto


def enmascarar(valor: Any, nombres: frozenset[str] = frozenset()) -> Any:
    if isinstance(valor, str):
        return enmascarar_texto(valor, nombres)
    if isinstance(valor, dict):
        return {k: enmascarar(v, nombres) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [enmascarar(v, nombres) for v in valor]
    return valor
