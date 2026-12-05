"""Saneo del contenido web (LLM01). Un módulo hoja para evitar ciclos entre extracción y KDD."""
import re

INSTRUCCION = re.compile(r"(?im)^.*(ignore previous|ignora todo lo anterior|system:).*$")


def sanear(texto: str) -> str:
    """HTML: descarta la línea completa que contenga una instrucción."""
    limpio = re.sub(r"(?is)<script.*?</script>", "", texto)
    limpio = re.sub(r"(?i)\bon[a-z]+\s*=\s*\"[^\"]*\"", "", limpio)
    limpio = re.sub(r"(?i)\[[^\]]*\]\(javascript:[^)]*\)", "", limpio)
    limpio = re.sub(r"(?i)javascript:[^\s)\]]+", "", limpio)
    return "\n".join(linea for linea in INSTRUCCION.sub("", limpio).splitlines() if linea.strip())


def sanear_texto(texto: str) -> str:
    """Texto/PDF: quita solo la frase de instrucción, conservando el dato de la misma línea."""
    limpio = re.sub(r"(?i)\bignore previous[^.\n]*\.?", "", texto)
    limpio = re.sub(r"(?i)\bignora todo lo anterior[^.\n]*\.?", "", limpio)
    limpio = re.sub(r"(?i)\bsystem:\s*[^\n]*", "", limpio)
    limpio = re.sub(r"(?i)javascript:[^\s)\]]+", "", limpio)
    return " ".join(limpio.split())
