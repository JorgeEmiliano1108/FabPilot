# GENERADO por infra/scripts/generar-seguridad.py desde libs/seguridad_servicio/. No editar a mano.
"""Saneo de contenido externo (LLM01). Un módulo hoja: C-11 extrae, C-10 y C-03 guardan, y los tres aplican la misma regla."""
import re

# `system:` solo es un marcador de rol al abrir línea o frase; «Hydraulic system: 200 bar» es un dato del manual.
_ROL = r"(?:^[ \t>*#\-]*|(?<=[.!?;:\]>|])[ \t]*)system:"
_FRASES = r"ignore previous|ignora todo lo anterior"
_LINEA_CON_INSTRUCCION = re.compile(rf"(?im)^.*(?:{_FRASES}).*$|^.*?(?:{_ROL}).*$")


def _sin_contenido_activo(texto: str) -> str:
    limpio = re.sub(r"(?is)<script.*?</script>", "", texto)
    limpio = re.sub(r"(?i)\bon[a-z]+\s*=\s*\"[^\"]*\"", "", limpio)
    limpio = re.sub(r"(?i)\[[^\]]*\]\(javascript:[^)]*\)", "", limpio)
    return re.sub(r"(?i)javascript:[^\s)\]]+", "", limpio)


def sanear(texto: str) -> str:
    """Markdown o HTML convertido: descarta la línea completa que contenga una instrucción."""
    limpio = _LINEA_CON_INSTRUCCION.sub("", _sin_contenido_activo(texto))
    return "\n".join(linea for linea in limpio.splitlines() if linea.strip())


def sanear_texto(texto: str) -> str:
    """Texto/PDF: quita solo la frase de instrucción, conservando el dato de la misma línea."""
    limpio = re.sub(rf"(?i)\b(?:{_FRASES})[^.\n]*\.?", "", texto)
    limpio = re.sub(rf"(?im){_ROL}[^\n]*", "", limpio)
    limpio = re.sub(r"(?i)javascript:[^\s)\]]+", "", limpio)
    return " ".join(limpio.split())
