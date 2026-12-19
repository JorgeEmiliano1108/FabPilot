"""S4 · Plan de mantenimiento determinista (ADR 0051).

No es una probabilidad de falla: calcula fechas desde la fecha de compra o el
último Paro planificado, aplica el intervalo aprobado y ajusta por Nivel de riesgo.
"""
from __future__ import annotations
from typing import Any

from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta
import re

FACTOR_POR_NIVEL = {"alto": 0.5, "medio": 0.75, "bajo": 1}
INTERVALO = re.compile(r"(?i)(\d+(?:[.,]\d+)?)\s*(meses?|d[ií]as?|semanas?)\b")
PRIORIDAD = {"vencido": 5, "proximo": 4, "sin_fecha_de_compra": 3, "sin_contador_de_horas": 2,
             "al_dia": 1, "sin_conocimiento_aprobado": 0}

# Modo Básico (ADR 0062): sin Manual aprobado el Plan no queda vacío; usa el intervalo por defecto.
TAREA_POR_DEFECTO = "Revisión general"
FUENTE_POR_DEFECTO = "Intervalo por defecto (sin Manual aprobado)"


def _estado_por_fecha(fecha: date, hoy: date) -> str:
    restantes = (fecha - hoy).days
    return "vencido" if restantes < 0 else "proximo" if restantes <= 7 else "al_dia"


def _tarea_por_defecto(fecha_base: date | None, nivel: str, intervalo_dias: int, hoy: date) -> "TareaDelPlan":
    """Una sola tarea de revisión general. Es la promesa del Modo Básico, no un relleno de la UI."""
    cada_cuanto = f"{intervalo_dias} días"
    if fecha_base is None:
        return TareaDelPlan(
            tarea=TAREA_POR_DEFECTO, cada_cuanto=cada_cuanto, fecha_sugerida=None,
            estado="sin_fecha_de_compra", fuente=FUENTE_POR_DEFECTO, pagina=None,
            documento_id=None, hash_contenido="", origen="intervalo_por_defecto",
        )
    dias = max(0, int(round(intervalo_dias * FACTOR_POR_NIVEL.get(nivel, 1))))
    fecha = fecha_base + timedelta(days=dias)
    return TareaDelPlan(
        tarea=TAREA_POR_DEFECTO, cada_cuanto=cada_cuanto, fecha_sugerida=fecha,
        estado=_estado_por_fecha(fecha, hoy), fuente=FUENTE_POR_DEFECTO, pagina=None,
        documento_id=None, hash_contenido="", origen="intervalo_por_defecto",
    )


def sumar_meses(fecha: date, meses: int) -> date:
    anio = fecha.year + (fecha.month - 1 + meses) // 12
    mes = (fecha.month - 1 + meses) % 12 + 1
    return date(anio, mes, min(fecha.day, monthrange(anio, mes)[1]))


@dataclass(frozen=True)
class TareaDelPlan:
    tarea: str
    cada_cuanto: str
    fecha_sugerida: date | None
    estado: str
    fuente: str
    pagina: int | None
    documento_id: int | None
    hash_contenido: str
    origen: str


@dataclass(frozen=True)
class Plan:
    maquina_id: int
    marca: str
    modelo: str
    fecha_compra: date | None
    nivel_de_riesgo: str
    tareas: list[TareaDelPlan]
    estado_general: str


def _numero(valor: Any) -> int | None:
    try:
        return int(valor) if valor else None
    except (TypeError, ValueError):
        return None


def _intervalo_de(tarea: dict[str, Any]) -> tuple[str, int | None, str]:
    meses = _numero(tarea.get("meses"))
    dias = _numero(tarea.get("dias"))
    horas = _numero(tarea.get("horas"))
    if horas:
        return "horas", horas, str(tarea.get("cada_cuanto") or f"{horas} horas")
    if meses:
        return "meses", meses, str(tarea.get("cada_cuanto") or f"{meses} meses")
    if dias:
        return "dias", dias, str(tarea.get("cada_cuanto") or f"{dias} dias")
    coincidencia = INTERVALO.search(str(tarea.get("cada_cuanto") or ""))
    if coincidencia:
        cantidad = int(float(coincidencia.group(1).replace(",", ".")))
        unidad = coincidencia.group(2).lower()
        if unidad.startswith("mes"):
            return "meses", cantidad, coincidencia.group(0)
        if unidad.startswith("sem"):
            return "dias", cantidad * 7, coincidencia.group(0)
        return "dias", cantidad, coincidencia.group(0)
    return "", None, str(tarea.get("cada_cuanto") or "")


def calcular_plan(*, maquina_id: int, marca: str, modelo: str, fecha_compra: date | None,
                  fecha_base: date | None, tareas: list[dict[str, Any]], nivel: str, hoy: date | None = None,
                  intervalo_por_defecto: int | None = None) -> Plan:
    """`intervalo_por_defecto` solo se usa sin Ficha aprobada: el Modo Básico nunca queda vacío."""
    hoy = hoy or date.today()
    factor = FACTOR_POR_NIVEL.get(nivel, 1)
    resultado: list[TareaDelPlan] = []
    for tarea in tareas:
        unidad, cantidad, cada_cuanto = _intervalo_de(tarea)
        if fecha_base is None:
            estado, fecha = "sin_fecha_de_compra", None
        elif unidad == "horas" or not cantidad:
            estado = "sin_contador_de_horas" if unidad == "horas" else "sin_intervalo"
            fecha = None
        else:
            fecha = sumar_meses(fecha_base, cantidad) if unidad == "meses" else fecha_base + timedelta(days=cantidad)
            dias = max(0, int(round((fecha - fecha_base).days * factor)))
            fecha = fecha_base + timedelta(days=dias)
            restantes = (fecha - hoy).days
            estado = "vencido" if restantes < 0 else "proximo" if restantes <= 7 else "al_dia"
        pagina = _numero(tarea.get("pagina"))
        documento_id = _numero(tarea.get("documento_id"))
        resultado.append(TareaDelPlan(
            tarea=str(tarea.get("tarea") or "")[:120], cada_cuanto=cada_cuanto,
            fecha_sugerida=fecha, estado=estado, fuente=str(tarea.get("fuente") or ""),
            pagina=pagina, documento_id=documento_id,
            hash_contenido=str(tarea.get("hash_contenido") or ""),
            origen="manual" if documento_id else "ficha",
        ))
    estado_general = max((t.estado for t in resultado), key=lambda e: PRIORIDAD.get(e, 0), default="sin_conocimiento_aprobado")
    if not resultado and intervalo_por_defecto:
        resultado.append(_tarea_por_defecto(fecha_base, nivel, intervalo_por_defecto, hoy))
        estado_general = resultado[0].estado
    if not resultado:
        estado_general = "sin_conocimiento_aprobado"
    return Plan(maquina_id=maquina_id, marca=marca, modelo=modelo, fecha_compra=fecha_compra,
                nivel_de_riesgo=nivel, tareas=resultado, estado_general=estado_general)
