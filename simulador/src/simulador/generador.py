"""Lecturas sintéticas con semilla fija (Plan: simulación de datos). Con la misma semilla se obtienen los mismos datos:
sirven para P-U05 (tablero) y P-A01..P-A03 (evaluación de agentes). NO estiman el efecto en una planta."""
import csv
import random
from collections.abc import Iterator
from datetime import datetime, timedelta, timezone

BASE = {"vibracion_mm_s": (2.5, 0.3), "temperatura_c": (45.0, 2.0)}   # [Supuesto] valores sanos: media, desviación
FALLA = {"vibracion_mm_s": 8.0, "temperatura_c": 70.0}                # [Supuesto] valores al final de la degradación


def generar(semilla: int, muestras: int, inicio: datetime, cada: timedelta = timedelta(minutes=15), degradar_desde: int | None = None) -> Iterator[dict]:
    """Rampa lineal desde `degradar_desde` hasta FALLA en la última muestra: debe producir alertas río abajo."""
    azar = random.Random(semilla)
    for i in range(muestras):
        avance = 0.0 if degradar_desde is None or i < degradar_desde else (i - degradar_desde + 1) / max(1, muestras - degradar_desde)
        yield {
            "marca_de_tiempo": (inicio + i * cada).astimezone(timezone.utc).isoformat(),
            "valores": {n: round(azar.gauss(m, s) + avance * (FALLA[n] - m), 3) for n, (m, s) in BASE.items()},
        }


def leer_csv(ruta: str) -> Iterator[dict]:
    """Carga de lecturas desde CSV (RF-04). Columnas: marca_de_tiempo y una por variable."""
    with open(ruta, newline="", encoding="utf-8") as f:
        for fila in csv.DictReader(f):
            yield {"marca_de_tiempo": fila.pop("marca_de_tiempo"), "valores": {k: float(v) for k, v in fila.items()}}
