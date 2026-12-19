"""Adaptadores de salida en memoria (TL-1, TL-3): mismo contrato que los HTTP, sin llamar a C-06 ni a C-03.

Sirven para desarrollo y pruebas. Cumplen las mismas suites de contrato que los reales (tests/contrato).
"""
from datetime import datetime

from ...dominio.modelos import LecturaResumen, PuntajeDeRiesgo, ResultadoDeRiesgo


class ProveedorDeLecturasMemoria:
    def __init__(self):
        self._lecturas: list[tuple[int, int, LecturaResumen]] = []

    def sembrar(self, pyme_id: int, maquina_id: int, lectura: LecturaResumen) -> None:
        """Alta fuera del puerto: en producción las lecturas las escribe C-06."""
        self._lecturas.append((pyme_id, maquina_id, lectura))

    def recientes(self, pyme_id: int, maquina_id: int, desde: datetime, hasta: datetime) -> list[LecturaResumen]:
        propias = [x for p, m, x in self._lecturas if (p, m) == (pyme_id, maquina_id) and desde <= x.marca_de_tiempo < hasta]
        return sorted(propias, key=lambda x: x.marca_de_tiempo, reverse=True)


class PublicadorDeAlertasMemoria:
    def __init__(self):
        self.creadas: list[PuntajeDeRiesgo] = []

    def crear(self, puntaje: PuntajeDeRiesgo) -> int:
        self.creadas.append(puntaje)
        return len(self.creadas)  # ID local, con el mismo significado que el `id` de la respuesta de C-03


class RegistroDePrediccionesMemoria:
    def __init__(self):
        self.registrados: list[ResultadoDeRiesgo] = []

    def registrar(self, resultado: ResultadoDeRiesgo) -> None:
        # Mismo contrato que el adaptador SQL (DT-24): la clave es la ventana y la primera fila prevalece.
        if all(r.id != resultado.id for r in self.registrados):
            self.registrados.append(resultado)
