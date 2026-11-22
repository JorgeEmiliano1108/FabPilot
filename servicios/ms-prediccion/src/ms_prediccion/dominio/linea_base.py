"""DT-25 / ADR 0013: validación temporal y detección de rampas (TL-6/TL-7).

La partición es por TIEMPO (nunca aleatoria): se entrena con lo anterior y se valida con lo posterior, sin fuga.
`es_atipico_sostenido` exige varias ventanas consecutivas por encima del umbral; un pico aislado no basta.
"""
from datetime import datetime
from typing import TypeVar

T = TypeVar("T")


def particion_temporal(puntos: list[tuple[datetime, T]], corte: datetime) -> tuple[list[tuple[datetime, T]], list[tuple[datetime, T]]]:
    tren = [p for p in puntos if p[0] < corte]
    valida = [p for p in puntos if p[0] >= corte]
    return tren, valida


def es_atipico_sostenido(valores: list[float], umbral: float, ventanas: int) -> bool:
    if len(valores) < ventanas:
        return False
    return all(v > umbral for v in valores[-ventanas:])
