"""Puertos de salida: lo que el dominio necesita del mundo exterior."""
from datetime import datetime
from typing import Protocol

from ..dominio.modelos import Dispositivo, Lectura, LecturaEntrante


class RepositorioDispositivos(Protocol):
    def buscar_por_hash_de_token(self, hash_token: str) -> Dispositivo | None: ...
    def registrar(self, dispositivo_id: str, pyme_id: int, maquina_id: int, token_hash: str) -> None: ...


class RepositorioLecturas(Protocol):
    def guardar(self, dispositivo: Dispositivo, lectura: LecturaEntrante) -> Lectura: ...

    def listar(self, pyme_id: int, maquina_id: int, desde: datetime, hasta: datetime, limite: int) -> list[Lectura]: ...


class RegistroDeRechazos(Protocol):
    def registrar(self, dispositivo_id: str | None, motivo: str) -> None: ...
