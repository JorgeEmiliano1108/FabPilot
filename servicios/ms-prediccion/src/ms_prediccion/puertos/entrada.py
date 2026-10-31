from typing import Protocol

from ..dominio.modelos import MaquinaAEvaluar, PuntajeDeRiesgo


class EvaluarMaquinaPuerto(Protocol):
    def __call__(self, maquina: MaquinaAEvaluar) -> PuntajeDeRiesgo: ...


class ConsultarRiesgoPuerto(Protocol):
    def __call__(self, pyme_id: int, maquina_id: int) -> PuntajeDeRiesgo | None: ...
