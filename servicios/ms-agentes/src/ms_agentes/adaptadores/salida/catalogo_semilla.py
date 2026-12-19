"""ADR 0030: fuentes de fichas técnicas para T-06.

`BuscadorCatalogoSemilla` es el adaptador por defecto: lee el catálogo curado que
R-01 aprueba en C-03 (fuente, URL oficial y fecha de verificación). Nunca inventa
marca/modelo y devuelve `None` si no hay ficha aprobada: el diagnóstico sigue siendo
válido con lecturas y paros.

`BuscadorFuenteVerificada` es un stub documentado para el post-MVP: define la interfaz
y el formato esperado de una fuente externa verificada, pero no hay integración en vivo
(sin API pública estable o con contrato corporativo).
"""
from typing import TYPE_CHECKING

from ...dominio.modelos import FichaTecnica

if TYPE_CHECKING:
    from .clientes_http import ClienteNucleo


class BuscadorCatalogoSemilla:
    def __init__(self, cliente: "ClienteNucleo") -> None:
        self._cliente = cliente

    def buscar(self, marca: str, modelo: str, pyme_id: int) -> FichaTecnica | None:
        return self._cliente.buscar_ficha(pyme_id, marca, modelo)


class BuscadorFuenteVerificada:
    """Stub: NO llamar en el MVP. Contrato reservado para RF-16 post-MVP."""

    def buscar(self, marca: str, modelo: str, pyme_id: int) -> FichaTecnica | None:
        raise NotImplementedError(
            "RF-16 post-MVP: requiere lista blanca, caché, timeout, sanitización anti-inyección "
            "y aprobación humana de cada ficha (ADR 0030). En este MVP usa BuscadorCatalogoSemilla."
        )
