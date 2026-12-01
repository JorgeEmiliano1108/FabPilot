"""Render determinista de la ficha curada a Markdown (RF-15/RF-16, ADR 0030).

Es una función pura: recibe datos aprobados y produce texto. No consulta red,
no interpreta instrucciones y no añade información que no esté en los datos.
La versión de máquina solo añade metadatos y calcula fechas para intervalos
de calendario; los intervalos por horas se muestran como texto, sin fecha falsa.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any


def fecha_proxima(fecha: date | None, meses: int | None) -> str:
    if fecha is None or not meses or meses < 1:
        return "No calculable sin horómetro"
    anio = fecha.year + (fecha.month - 1 + meses) // 12
    mes = (fecha.month - 1 + meses) % 12 + 1
    dia = min(fecha.day, _ultimo_dia(anio, mes))
    return date(anio, mes, dia).isoformat()


def _ultimo_dia(anio: int, mes: int) -> int:
    if mes == 12:
        return 31
    return (date(anio, mes + 1, 1) - timedelta(days=1)).day


def _tabla(mantenimiento: list[dict[str, Any]], fecha_compra: date | None) -> list[str]:
    filas = [
        "| Tarea | Cómo | Cada cuánto | Próxima | Fuente |",
        "|---|---|---|---|---|",
    ]
    for item in mantenimiento:
        tarea = str(item.get("tarea") or "").replace("|", "\\|")
        como = str(item.get("como") or "").replace("|", "\\|")
        cada = str(item.get("cada_cuanto") or "").replace("|", "\\|")
        fuente = str(item.get("fuente") or "").replace("|", "\\|")
        proxima = fecha_proxima(fecha_compra, item.get("meses"))
        filas.append(f"| {tarea} | {como} | {cada} | {proxima} | {fuente} |")
    return filas


def render_ficha_de_modelo(ficha: Any) -> str:
    """Markdown de la ficha de modelo, listo para aprobación y consulta."""
    nombre = str(getattr(ficha, "nombre", "") or f"{getattr(ficha, 'marca', '')} {getattr(ficha, 'modelo', '')}".strip())
    verificacion = getattr(ficha, "fecha_verificacion", None)
    lineas = [
        "---",
        f"ficha_id: {getattr(ficha, 'pk', '') or ''}",
        f"marca: {getattr(ficha, 'marca', '')}",
        f"modelo: {getattr(ficha, 'modelo', '')}",
        f"estado: {'aprobada' if getattr(ficha, 'aprobado', False) else 'pendiente'}",
        f"fecha_verificacion: {verificacion.isoformat() if verificacion else ''}",
        "---",
        "",
        f"# Ficha de modelo: {nombre}",
        "",
        "## Uso previsto",
        "",
        str(getattr(ficha, "uso_previsto", "") or "Sin información aprobada."),
        "",
        "## Mantenimiento recomendado",
        "",
        *_tabla(list(getattr(ficha, "mantenimiento", []) or []), None),
        "",
        "## Fuente",
        "",
        f"- Fuente: {getattr(ficha, 'fuente', '') or 'Sin fuente'}",
        f"- URL oficial: {getattr(ficha, 'url_oficial', '') or 'Sin URL'}",
    ]
    return "\n".join(lineas).strip() + "\n"


def render_ficha_de_maquina(ficha: Any, maquina: Any) -> str:
    """Ficha por máquina: contenido del modelo + fecha de compra y próximas fechas."""
    base = render_ficha_de_modelo(ficha)
    fecha_compra = getattr(maquina, "fecha_compra", None)
    nombre = str(getattr(maquina, "nombre", "") or "Máquina")
    lineas = [
        base,
        "",
        "## Máquina",
        "",
        f"- Nombre: {nombre}",
        f"- Fecha de compra: {fecha_compra.isoformat() if fecha_compra else 'No registrada'}",
        "- Nota: las próximas fechas se calculan desde la fecha de compra solo para intervalos de calendario.",
        "",
        "## Mantenimiento con fechas calculadas",
        "",
        *_tabla(list(getattr(ficha, "mantenimiento", []) or []), fecha_compra),
    ]
    return "\n".join(lineas).strip() + "\n"
