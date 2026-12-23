"""Extracción asistida de tareas de mantenimiento (ADR 0050, S3).

Determinista: solo crea candidatas cuando el texto trae un intervalo numérico o
una frecuencia explícita. Nunca inventa intervalos y nunca confirma: R-04 revisa
y edita cada tarea antes de que llegue a la Ficha de modelo.
"""
import re

from typing import Any
from .saneo import sanear_texto

INTERVALO = re.compile(r"(?i)\bcada\s+(\d+(?:[.,]\d+)?)\s*(horas?|h|meses?|d[ií]as?|d|km|kil[oó]metros?)\b")
FRECUENCIA = re.compile(r"(?i)\b(diariament\w*|semanal\w*|mensual\w*|anual\w*|diario)\b")
VERBO = re.compile(r"(?i)^(cambiar|revisar|inspeccionar|lubricar|limpiar|apretar|ajustar|verificar|medir|sustituir|rellenar|drenar)\b")
MARCA_PAGINA = re.compile(r"(?i)<!--\s*pagina:\s*(\d+)\s*-->")
UNIDADES = {
    "hora": "horas", "horas": "horas", "h": "horas",
    "mes": "meses", "meses": "meses",
    "dia": "dias", "días": "dias", "dias": "dias", "d": "dias",
    "km": "km", "kilometro": "km", "kilómetro": "km", "kilometros": "km", "kilómetros": "km",
}
CANONICAS = {"diario": "diario", "diariamente": "diario", "semanal": "semanal",
             "semanalmente": "semanal", "mensual": "mensual", "mensualmente": "mensual",
             "anual": "anual", "anualmente": "anual"}


def _limpiar_tarea(texto: str) -> str:
    return re.sub(r"\s+", " ", texto).strip(" .;,:-")


def tareas_de_mantenimiento(markdown: str) -> list[dict[str, Any]]:
    pagina, tareas, vistas = 1, [], set()
    for linea_cruda in markdown.splitlines():
        marca = MARCA_PAGINA.search(linea_cruda)
        if marca:
            pagina = int(marca.group(1))
            continue
        if not linea_cruda.strip() or linea_cruda.lstrip().startswith("#"):
            continue
        linea = sanear_texto(linea_cruda)
        if not VERBO.match(linea):
            continue
        numerico = INTERVALO.search(linea)
        frecuencia = FRECUENCIA.search(linea)
        if numerico:
            cantidad = numerico.group(1).replace(",", ".")
            if "." in cantidad:
                cantidad = cantidad.rstrip("0").rstrip(".")
            unidad = UNIDADES.get(numerico.group(2).lower(), "dias")
            cada_cuanto, confianza, fin = f"{cantidad} {unidad}", 0.9, numerico.end()
        elif frecuencia:
            cada_cuanto = CANONICAS.get(frecuencia.group(1).lower(), "diario")
            unidad = "dias"
            confianza, fin = 0.6, frecuencia.start()
        else:
            continue
        tarea = _limpiar_tarea(linea[:fin if not numerico else numerico.start()])
        if len(tarea) < 4:
            continue
        clave = (tarea.lower(), cada_cuanto)
        if clave in vistas:
            continue
        vistas.add(clave)
        tareas.append({
            "tarea": tarea[:120], "como": "", "cada_cuanto": cada_cuanto, "unidad": unidad,
            "pagina": pagina, "confianza": confianza, "texto": linea_cruda.strip()[:300],
            "confirmada": False,
        })
    return tareas
