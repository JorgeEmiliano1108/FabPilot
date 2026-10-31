"""Puertos de entrada: los casos de uso que ofrece el dominio a los adaptadores de entrada."""
from datetime import datetime
from typing import Protocol

from ..dominio.modelos import Lectura, LecturaEntrante


class RecibirLecturaPuerto(Protocol):
    def __call__(self, token: str, lectura: LecturaEntrante) -> Lectura: ...


class ConsultarLecturasPuerto(Protocol):
    def __call__(self, pyme_id: int, maquina_id: int, desde: datetime, hasta: datetime, limite: int) -> list[Lectura]: ...
