from datetime import datetime
from typing import Protocol

from ..dominio.modelos import LecturaResumen, PuntajeDeRiesgo


class ProveedorDeLecturas(Protocol):
    """Único camino a las lecturas: la API de C-06."""
    def recientes(self, pyme_id: int, maquina_id: int, desde: datetime, hasta: datetime, limite: int = 5000) -> list[LecturaResumen]: ...


class ModeloDeRiesgo(Protocol):
    def puntuar(self, lecturas: list[LecturaResumen]) -> float: ...


class PublicadorDeAlertas(Protocol):
    """Crea la alerta en C-03 por su endpoint interno (SA-03)."""
    def crear(self, puntaje: PuntajeDeRiesgo) -> None: ...


class AlmacenDeRiesgo(Protocol):
    def guardar(self, puntaje: PuntajeDeRiesgo) -> None: ...
    def obtener(self, pyme_id: int, maquina_id: int) -> PuntajeDeRiesgo | None: ...


class RegistroDePredicciones(Protocol):
    """DT-24 / ADR 0015: TODA predicción deja registro auditable, con o sin alerta."""
    def registrar(self, puntaje: PuntajeDeRiesgo, lecturas_ids: list[str]) -> None: ...
