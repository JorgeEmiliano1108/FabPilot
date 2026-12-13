from typing import Protocol

from ..dominio.modelos import MaquinaAEvaluar, PuntajeDeRiesgo


class EvaluarMaquinaPuerto(Protocol):
    def __call__(self, maquina: MaquinaAEvaluar) -> PuntajeDeRiesgo | None: ...  # None: sin Lecturas (Modo Básico)


class ConsultarRiesgoPuerto(Protocol):
    def __call__(self, pyme_id: int, maquina_id: int) -> PuntajeDeRiesgo | None: ...
