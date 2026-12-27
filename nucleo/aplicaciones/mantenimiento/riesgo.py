"""Intervalo por defecto y su ajuste por Nivel de riesgo (ADR 0051, ADR 0062)."""
from decimal import Decimal
from typing import Any

from nucleo_comun.entorno import leer_int

INTERVALO_POR_DEFECTO = 180
FACTOR_POR_NIVEL = {"alto": 0.5, "medio": 0.75, "bajo": 1}


def intervalo() -> int:
    """Días entre revisiones sin Manual aprobado. Configurable; 180 es un supuesto declarado."""
    return leer_int("INTERVALO_MANTENIMIENTO_DIAS", INTERVALO_POR_DEFECTO)


def nivel_de_alerta(alerta: Any) -> str:
    """El Nivel de riesgo según la última Alerta. Describe anomalía, no probabilidad de falla (CONTEXT.md)."""
    if alerta is None or alerta.puntaje <= alerta.umbral * Decimal("0.75"):
        return "bajo"
    return "alto" if alerta.puntaje > alerta.umbral else "medio"
