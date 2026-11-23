"""DT-60 / LLM10: presupuesto restante de una ejecución, publicado sin cambiar la firma del puerto.

Es un módulo profundo: `ModeloConLimites` lo publica alrededor de cada llamada al modelo y el adaptador lee
`presupuesto_actual()` para fijar `max_tokens` y `timeout`. Así ningún doble de `ModeloDeLenguaje` cambia.
"""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass


@dataclass(frozen=True)
class Presupuesto:
    tokens: int
    segundos: float


_presupuesto_actual: ContextVar[Presupuesto | None] = ContextVar("presupuesto_actual", default=None)


def presupuesto_actual() -> Presupuesto | None:
    return _presupuesto_actual.get()


def publicar(presupuesto: Presupuesto):
    """Devuelve un gestor de contexto que publica el presupuesto y restaura el anterior."""
    @contextmanager
    def _publicar():
        token = _presupuesto_actual.set(presupuesto)
        try:
            yield
        finally:
            _presupuesto_actual.reset(token)

    return _publicar()
