from datetime import datetime
from typing import Any, Protocol

from ..dominio.controlador import ControlDeEjecucion
from ..dominio.herramientas import HerramientasDeAlerta
from ..dominio.modelos import ContextoDeAlerta, Diagnostico, FichaTecnica, FragmentoDeConocimiento, LecturaResumen, ParoResumen, PropuestaDeConversacion, PropuestaDeDiagnostico, PropuestaDeRepuesto, Repuesto, ResultadoDeEjecucion, Riesgo


class LectorDeLecturas(Protocol):      # T-01 → C-06
    def leer(self, pyme_id: int, maquina_id: int, desde: datetime, hasta: datetime) -> list[LecturaResumen]: ...


class ConsultorDeRiesgo(Protocol):     # T-02 → C-05
    def consultar(self, pyme_id: int, maquina_id: int) -> Riesgo | None: ...


class LectorDeHistorialParos(Protocol):  # T-03 → C-03
    def leer(self, pyme_id: int, maquina_id: int, desde: datetime) -> list[ParoResumen]: ...


class BuscadorDeRepuestos(Protocol):   # T-04 → C-03
    def buscar(self, pyme_id: int, texto: str) -> list[Repuesto]: ...


class CreadorDeBorradores(Protocol):   # T-05 → C-03. Solo crea borradores: no existe un puerto que apruebe.
    def crear(self, pyme_id: int, alerta_id: int, repuesto_id: int, cantidad: int) -> str: ...


class BuscadorDeFichas(Protocol):  # T-06 → catálogo semilla aprobado (ADR 0030)
    def buscar(self, marca: str, modelo: str, pyme_id: int) -> FichaTecnica | None: ...


class BuscadorDeConocimiento(Protocol):  # T-07 → C-10 en C-03, solo fragmentos aprobados (ADR 0044)
    def buscar(self, *, pyme_id: int, marca: str, modelo: str, consulta: str) -> list[FragmentoDeConocimiento]: ...


class ModeloDeLenguaje(Protocol):      # E-01
    tokens_ultima_llamada: int

    def diagnosticar(self, contexto: dict[str, Any]) -> PropuestaDeDiagnostico: ...
    def elegir_repuesto(self, contexto: dict[str, Any], candidatos: list[Repuesto]) -> PropuestaDeRepuesto | None: ...


class ModeloDeConversacion(Protocol):      # E-01, solo lectura (ADR 0052)
    tokens_ultima_llamada: int

    def responder_conversacion(self, contexto: dict[str, Any]) -> PropuestaDeConversacion: ...


class EjecutorDeGrafo(Protocol):
    def ejecutar(self, contexto: ContextoDeAlerta, herramientas: HerramientasDeAlerta, control: ControlDeEjecucion, traza_id: str) -> ResultadoDeEjecucion: ...


class RegistroDeDiagnosticos(Protocol):  # salida hacia C-03, con token SA-02
    def guardar(self, *, pyme_id: int, maquina_id: int, alerta_id: int, diagnostico: Diagnostico, traza_id: str) -> None: ...

    def informar_etapa(self, *, pyme_id: int, maquina_id: int, alerta_id: int, traza_id: str, etapa: str) -> None: ...


class Trazador(Protocol):              # E-02
    def registrar(self, traza: dict[str, Any]) -> None: ...


class ModeloDeAgentes(ModeloDeLenguaje, ModeloDeConversacion, Protocol):
    """E-01 completo: el mismo proveedor sirve al grafo y a la Conversación (lo que ocupa `Adaptadores.modelo`)."""
