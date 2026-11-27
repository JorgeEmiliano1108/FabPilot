"""Dataset sintético etiquetado para C-05 (ADR 0013, C-1).

Los datos son los del simulador C-09: lecturas sanas con ruido gaussiano y una rampa
lineal hacia `FALLA`. La etiqueta es la fracción de avance de esa rampa, que el
simulador conoce exactamente: con datos sintéticos la verdad es conocida y no hace
falta inventar una probabilidad de falla (CONTEXTO.md).

La partición es por semilla, nunca aleatoria sobre marcas de tiempo: así una lectura
posterior de una serie nunca aparece en entrenamiento mientras su predecesora está en
test (sin fuga temporal).
"""
import random
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

BASE = {"vibracion_mm_s": (2.5, 0.3), "temperatura_c": (45.0, 2.0)}
FALLA = {"vibracion_mm_s": 8.0, "temperatura_c": 70.0}
PASO = timedelta(minutes=15)
MUESTRAS = 72           # 18 h de lecturas
LOOKBACK = 24           # 6 h (24 lecturas a 15 min), declarado en el model card
DEGRADAR_DESDE = 24     # la rampa empieza en la lectura 24
SEMILLAS_ENTREGO = (1, 2, 3, 4, 5, 6, 7, 8)
SEMILLAS_PRUEBA = (11, 12, 13, 14)


@dataclass(frozen=True)
class Observacion:
    semilla: int
    marca_de_tiempo: datetime
    valores: dict[str, float]
    avance: float


def serie(semilla: int, degradar: bool = True) -> list[Observacion]:
    azar = random.Random(semilla)
    inicio = datetime(2026, 1, 1, tzinfo=timezone.utc)
    salida = []
    for i in range(MUESTRAS):
        avance = 0.0
        if degradar and i >= DEGRADAR_DESDE:
            avance = (i - DEGRADAR_DESDE + 1) / max(1, MUESTRAS - DEGRADAR_DESDE)
        valores = {
            nombre: round(azar.gauss(media, desviacion) + avance * (FALLA[nombre] - media), 4)
            for nombre, (media, desviacion) in BASE.items()
        }
        salida.append(Observacion(semilla, inicio + i * PASO, valores, avance))
    return salida


def ventanas(semillas: tuple[int, ...]) -> tuple[list[list[Observacion]], list[float]]:
    """Ventanas de LOOKBACK lecturas y su etiqueta (avance al final de la ventana)."""
    x: list[list[Observacion]] = []
    y: list[float] = []
    for semilla in semillas:
        # Dos series por semilla: una degrada y otra sana. Se mantienen separadas para
        # que una ventana no cruce el final de una con el inicio de la otra.
        for degradar in (True, False):
            lecturas = serie(semilla, degradar=degradar)
            for i in range(LOOKBACK, len(lecturas)):
                x.append(lecturas[i - LOOKBACK:i])
                y.append(lecturas[i].avance)
    return x, y
