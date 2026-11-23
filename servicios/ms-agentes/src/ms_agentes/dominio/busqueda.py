"""DT-26 / DT-61: semántica única de la búsqueda de Repuestos (T-04).

La causa probable del modelo es un dato no confiable: se sanea antes de llegar aquí. Esta función normaliza
acentos y mayúsculas y descarta palabras cortas, de modo que una frase con acentos o palabras vacías no impida
encontrar un Repuesto que sí está en el catálogo de la PYME.
"""
import re
import unicodedata

LONGITUD_MINIMA = 4


def normalizar(texto: str) -> str:
    """Minúsculas sin acentos; los caracteres que no son palabra se tratan como separadores."""
    sin_acentos = "".join(c for c in unicodedata.normalize("NFD", str(texto or "").lower()) if unicodedata.category(c) != "Mn")
    return " ".join(re.findall(r"\w+", sin_acentos))


def palabras_de_busqueda(texto: str) -> list[str]:
    """Palabras normalizadas de cuatro letras o más, sin duplicados y en orden estable."""
    return list(dict.fromkeys(p for p in normalizar(texto).split() if len(p) >= LONGITUD_MINIMA))


def coincide(nombre: str, palabras: list[str]) -> bool:
    """Un nombre coincide si contiene alguna de las palabras de búsqueda normalizadas."""
    normalizado = normalizar(nombre)
    return any(p in normalizado for p in palabras)
