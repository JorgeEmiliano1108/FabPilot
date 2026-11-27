"""T4-bis: clasificador estadístico calibrado, plan B promovible (C-2/C-3).

No aprende: compara la ventana contra los parámetros sanos del simulador y devuelve
una señal monótona con la rampa. Se usa solo si la red no alcanza Spearman ≥ 0.7 en
test; en ese caso el model card lo declara y la red queda entrenada pero no promovida.
"""
from .modelo_red import VARIABLES, caracteristicas

PARAMETROS_SANOS = {"vibracion_mm_s": (2.5, 0.3), "temperatura_c": (45.0, 2.0)}


class ModeloEstadistico:
    def __init__(self, escala: float = 4.0):
        self._escala = escala

    def puntuar(self, lecturas: list) -> float:
        if not lecturas:
            return 0.0
        rasgos = caracteristicas(lecturas)
        señal = 0.0
        for i, nombre in enumerate(VARIABLES):
            media_sana, desviacion_sana = PARAMETROS_SANOS[nombre]
            media = rasgos[i * 4]
            z = (media - media_sana) / desviacion_sana
            señal = max(señal, z / self._escala)
        return float(min(1.0, max(0.0, señal)))
