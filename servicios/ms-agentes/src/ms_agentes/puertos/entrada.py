from typing import Protocol

from ..dominio.modelos import ContextoDeAlerta, ResultadoDeEjecucion


class EjecutarDiagnosticoPuerto(Protocol):
    def __call__(self, contexto: ContextoDeAlerta) -> ResultadoDeEjecucion: ...
