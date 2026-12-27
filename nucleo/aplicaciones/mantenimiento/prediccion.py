"""Próxima revisión y costo aproximado del paro (ADR 0069).

Aritmética sobre lo que el Técnico registró; sin modelo de lenguaje y sin base de datos. No predice una falla: estima
cuándo conviene revisar y cuánto cuesta un paro típico de esa Máquina.
"""
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from statistics import median

from django.utils import timezone

from .plan import estado_por_fecha

FALLAS_PARA_TENDENCIA = 3


@dataclass(frozen=True)
class Prediccion:
    fecha: date | None
    base: str                        # «ficha», «intervalo_por_defecto» o «fallas»
    estado: str                      # «vencido», «proximo», «al_dia» o «sin_fecha_de_compra»
    horas_estimadas: Decimal | None
    costo_estimado: Decimal | None
    faltan: list[str]                # datos que mejorarían la estimación


def predecir(*, fecha_compra: date | None, fecha_del_plan: date | None, origen_del_plan: str,
             ultima_revision: date | None, fallas: list[tuple[datetime, datetime | None]],
             costo_hora: Decimal | None, hoy: date) -> Prediccion:
    """`fallas` son los paros no planificados de la Máquina, como (inicio, fin)."""
    fecha, base = fecha_del_plan, origen_del_plan
    por_fallas = _por_fallas(fallas, ultima_revision)
    if por_fallas and (fecha is None or por_fallas < fecha):
        fecha, base = por_fallas, "fallas"
    if fecha and fecha_compra:
        fecha = max(fecha, fecha_compra)

    duraciones = [(fin - inicio).total_seconds() / 3600 for inicio, fin in fallas if fin]
    horas = Decimal(str(median(duraciones))).quantize(Decimal("0.1"), ROUND_HALF_UP) if duraciones else None
    costo = (horas * costo_hora).quantize(Decimal("0.01"), ROUND_HALF_UP) if horas is not None and costo_hora else None
    faltan = [nombre for nombre, falta in (("fecha_compra", fecha_compra is None), ("costo_hora", not costo_hora),
                                           ("paros", horas is None)) if falta]
    return Prediccion(fecha=fecha, base=base, estado=estado_por_fecha(fecha, hoy) if fecha else "sin_fecha_de_compra",
                      horas_estimadas=horas, costo_estimado=costo, faltan=faltan)


def _por_fallas(fallas: list[tuple[datetime, datetime | None]], ultima_revision: date | None) -> date | None:
    """La mediana del tiempo entre fallas, contada desde la última falla o revisión."""
    dias = sorted(timezone.localdate(inicio) for inicio, _ in fallas)
    if len(dias) < FALLAS_PARA_TENDENCIA:
        return None
    separacion = median((b - a).days for a, b in zip(dias, dias[1:]))
    desde = max(dias[-1], ultima_revision) if ultima_revision else dias[-1]
    return desde + timedelta(days=round(separacion))
