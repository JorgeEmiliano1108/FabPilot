from datetime import datetime
from typing import Protocol

from ..dominio.controlador import ControlDeEjecucion
from ..dominio.herramientas import HerramientasDeAlerta
from ..dominio.maquina import PerfilDeMaquina
from ..dominio.modelos import ContextoDeAlerta, LecturaResumen, ParoResumen, PropuestaDeDiagnostico, PropuestaDeRepuesto, Repuesto, ResultadoDeEjecucion, Riesgo


class LectorDeLecturas(Protocol):      # T-01 → C-06
    def leer(self, pyme_id: int, maquina_id: int, desde: datetime, hasta: datetime, limite: int = 5000) -> list[LecturaResumen]: ...


class ConsultorDeRiesgo(Protocol):     # T-02 → C-05
    def consultar(self, pyme_id: int, maquina_id: int) -> Riesgo | None: ...


class LectorDePerfilDeMaquina(Protocol):  # T-06 → C-03
    def leer_perfil(self, pyme_id: int, maquina_id: int) -> PerfilDeMaquina | None: ...


class LectorDeHistorialParos(Protocol):  # T-03 → C-03
    def leer(self, pyme_id: int, maquina_id: int, desde: datetime) -> list[ParoResumen]: ...


class BuscadorDeRepuestos(Protocol):   # T-04 → C-03
    def buscar(self, pyme_id: int, texto: str) -> list[Repuesto]: ...


class CreadorDeBorradores(Protocol):   # T-05 → C-03. Solo crea borradores: no existe un puerto que apruebe.
    def crear(self, pyme_id: int, alerta_id: int, repuesto_id: int, cantidad: int) -> str: ...


class ModeloDeLenguaje(Protocol):      # E-01
    tokens_ultima_llamada: int

    def diagnosticar(self, contexto: dict) -> PropuestaDeDiagnostico: ...
    def elegir_repuesto(self, contexto: dict, candidatos: list[Repuesto]) -> PropuestaDeRepuesto | None: ...


class EjecutorDeGrafo(Protocol):
    def ejecutar(self, contexto: ContextoDeAlerta, herramientas: HerramientasDeAlerta, control: ControlDeEjecucion, traza_id: str) -> ResultadoDeEjecucion: ...


class Trazador(Protocol):              # E-02
    def registrar(self, traza: dict) -> None: ...
