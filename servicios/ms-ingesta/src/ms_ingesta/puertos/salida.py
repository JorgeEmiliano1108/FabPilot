"""Puerto de salida de C-11: solo descarga texto de la allowlist."""
from typing import Protocol


class Descargador(Protocol):
    def descargar(self, url: str) -> tuple[str, str]:
        """Devuelve (texto, tipo MIME). Nunca sigue redirecciones."""
