"""Control de consumo por ejecución (RNF-07, LLM10, API4:2023): pasos, tiempo y tokens."""
import time
from collections.abc import Callable

from .errores import LimiteExcedido
from .limites import MAX_PASOS, MAX_SEGUNDOS, MAX_TOKENS


class ControlDeEjecucion:
    def __init__(self, max_pasos: int = MAX_PASOS, max_segundos: float = MAX_SEGUNDOS, max_tokens: int = MAX_TOKENS, reloj: Callable[[], float] = time.monotonic):
        self._max_pasos, self._max_segundos, self._max_tokens, self._reloj = max_pasos, max_segundos, max_tokens, reloj
        self._inicio = reloj()
        self.pasos = 0
        self.tokens = 0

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

    def segundos_restantes(self) -> float:
        """DT-60: lo que queda del tiempo; cada llamada al modelo se acota con esto."""
        return max(0.0, self._max_segundos - (self._reloj() - self._inicio))

    def tokens_restantes(self) -> int:
        return max(0, self._max_tokens - self.tokens)

    def _vigilar(self) -> None:
        if self._reloj() - self._inicio > self._max_segundos:
            raise LimiteExcedido(f"se llegó al máximo de {self._max_segundos:g} s")
        if self.tokens > self._max_tokens:
            raise LimiteExcedido(f"se llegó al máximo de {self._max_tokens} tokens")
