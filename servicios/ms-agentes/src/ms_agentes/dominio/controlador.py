"""Control de consumo por ejecución (RNF-07, LLM10, API4:2023): pasos, tiempo y tokens."""
import time

from .errores import LimiteExcedido
from .limites import MAX_PASOS, MAX_SEGUNDOS, MAX_TOKENS
from .presupuesto import Presupuesto


class ControlDeEjecucion:
    def __init__(self, max_pasos: int = MAX_PASOS, max_segundos: float = MAX_SEGUNDOS, max_tokens: int = MAX_TOKENS, reloj=time.monotonic):
        self._max_pasos, self._max_segundos, self._max_tokens, self._reloj = max_pasos, max_segundos, max_tokens, reloj
        self._inicio = reloj()
        self.pasos = 0
        self.tokens = 0

    def presupuesto_restante(self) -> Presupuesto:
        """DT-60: tokens y segundos aún disponibles ANTES de una llamada al modelo."""
        consumido = self._reloj() - self._inicio
        return Presupuesto(tokens=max(0, self._max_tokens - self.tokens), segundos=max(0.0, self._max_segundos - consumido))

    def registrar_paso(self) -> None:
        """Se llama al entrar a cada nodo del grafo. Lanza `LimiteExcedido` si se rebasa un tope."""
        self.pasos += 1
        if self.pasos > self._max_pasos:
            raise LimiteExcedido(f"se llegó al máximo de {self._max_pasos} pasos")
        self._vigilar()

    def registrar_tokens(self, tokens: int) -> None:
        """Cuenta el consumo de una llamada al modelo; no es un paso del grafo."""
        self.tokens += tokens
        self._vigilar()

    def _vigilar(self) -> None:
        if self._reloj() - self._inicio > self._max_segundos:
            raise LimiteExcedido(f"se llegó al máximo de {self._max_segundos:g} s")
        if self.tokens > self._max_tokens:
            raise LimiteExcedido(f"se llegó al máximo de {self._max_tokens} tokens")
