"""Adaptador del modelo de riesgo: red neuronal MLP entrenada con datos sintéticos (T4).

Solo vive en `adaptadores/salida`: el dominio y los puertos no importan scikit-learn
ni numpy (RNF-02, import-linter). El artefacto se carga por ruta y su versión y hash
están declarados en `modelos/riesgo-v1.meta.json`.
"""
from pathlib import Path

import joblib

VARIABLES = ("vibracion_mm_s", "temperatura_c")
RUTA_POR_DEFECTO = Path(__file__).resolve().parents[4] / "modelos" / "riesgo-v1.joblib"


def caracteristicas(lecturas) -> list[float]:
    """Resumen de una ventana de 6 h: media, desviación, máximo y pendiente por variable.

    Interfaz deliberadamente pequeña: acepta cualquier objeto con `.valores` y funciona
    igual con `LecturaResumen` (C-05) que con `Observacion` (generador de datos).
    """
    salida: list[float] = []
    for nombre in VARIABLES:
        serie = [float(getattr(x, "valores", {}).get(nombre, 0.0)) for x in lecturas]
        if not serie:
            salida.extend([0.0] * 4)
            continue
        media = sum(serie) / len(serie)
        desviacion = (sum((x - media) ** 2 for x in serie) / len(serie)) ** 0.5
        tercio = max(1, len(serie) // 3)
        pendiente = (sum(serie[-tercio:]) / len(serie[-tercio:])) - (sum(serie[:tercio]) / len(serie[:tercio]))
        salida.extend([media, desviacion, max(serie), pendiente])
    return salida


class ModeloRedNeuronal:
    """Satisface el puerto `ModeloDeRiesgo.puntuar(lecturas) -> float`."""

    def __init__(self, ruta: Path | str = RUTA_POR_DEFECTO):
        self._ruta = Path(ruta)
        if not self._ruta.exists():
            raise RuntimeError(f"No existe el artefacto del modelo: {self._ruta}. Entrena con python -m ms_prediccion.datos.entrenar")
        self._modelo = joblib.load(self._ruta)

    def puntuar(self, lecturas: list) -> float:
        if not lecturas:
            return 0.0
        prediccion = self._modelo.predict([caracteristicas(lecturas)])[0]
        return float(min(1.0, max(0.0, prediccion)))
