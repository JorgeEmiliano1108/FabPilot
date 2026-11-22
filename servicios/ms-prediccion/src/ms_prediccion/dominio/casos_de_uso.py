"""Casos de uso de C-05. Leen lecturas SOLO por el puerto hacia C-06 (P-I02) y no tocan ninguna base."""
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING

from .modelos import MaquinaAEvaluar, PuntajeDeRiesgo

if TYPE_CHECKING:  # Solo para anotar tipos (ADR 0012).
    from ..puertos.salida import AlmacenDeRiesgo

VENTANA_DE_LECTURAS = timedelta(hours=24)  # [Supuesto] el modelo se entrena fuera de alcance; ventana inicial simple


class EvaluarMaquina:
    """RF-06: calcula el puntaje de una máquina y, si supera su umbral, crea la alerta (una sola vez por evaluación)."""

    def __init__(self, lecturas, modelo, alertas, almacen, ahora=lambda: datetime.now(timezone.utc), registro=None):
        self._lecturas, self._modelo, self._alertas, self._almacen, self._ahora = lecturas, modelo, alertas, almacen, ahora
        self._registro = registro       # DT-24: opcional para no romper llamadores existentes

    def __call__(self, maquina: MaquinaAEvaluar) -> PuntajeDeRiesgo:
        ahora = self._ahora()
        lecturas = self._lecturas.recientes(maquina.pyme_id, maquina.maquina_id, ahora - VENTANA_DE_LECTURAS, ahora)
        valor = min(1.0, max(0.0, self._modelo.puntuar(lecturas)))  # el modelo nunca saca el puntaje de [0, 1]
        puntaje = PuntajeDeRiesgo(pyme_id=maquina.pyme_id, maquina_id=maquina.maquina_id, valor=valor, umbral=maquina.umbral, calculado_en=ahora)
        self._almacen.guardar(puntaje)
        if self._registro is not None:
            self._registro.registrar(puntaje, [l.id for l in lecturas])
        if puntaje.supera_el_umbral:
            self._alertas.crear(puntaje)
        return puntaje


class ConsultarRiesgo:
    """T-02 (consultar_riesgo): lee el último puntaje de UNA máquina."""

    def __init__(self, almacen: "AlmacenDeRiesgo"):
        self._almacen = almacen

    def __call__(self, pyme_id: int, maquina_id: int) -> PuntajeDeRiesgo | None:
        return self._almacen.obtener(pyme_id, maquina_id)
