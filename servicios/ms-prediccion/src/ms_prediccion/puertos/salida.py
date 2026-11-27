from datetime import datetime
from typing import Protocol

from ..dominio.modelos import LecturaResumen, PuntajeDeRiesgo


class ProveedorDeLecturas(Protocol):
    """Único camino a las lecturas: la API de C-06."""
    def recientes(self, pyme_id: int, maquina_id: int, desde: datetime, hasta: datetime) -> list[LecturaResumen]: ...


class ModeloDeRiesgo(Protocol):
    def puntuar(self, lecturas: list[LecturaResumen]) -> float: ...


class PublicadorDeAlertas(Protocol):
    """Crea la alerta en C-03 por su endpoint interno (SA-03).

    Devuelve el ID de la alerta creada (o None si no se creó): el lote lo necesita para pedir el diagnóstico.
    """
    def crear(self, puntaje: PuntajeDeRiesgo) -> int | None: ...


class SolicitadorDeDiagnosticos(Protocol):
    """Pide a C-04 el diagnóstico de una alerta (SA-01). Devuelve su traza o None si falló cerrado."""
    def solicitar(self, *, pyme_id: int, maquina_id: int, alerta_id: int) -> str | None: ...


class AlmacenDeRiesgo(Protocol):
    def guardar(self, puntaje: PuntajeDeRiesgo) -> None: ...
    def obtener(self, pyme_id: int, maquina_id: int) -> PuntajeDeRiesgo | None: ...
