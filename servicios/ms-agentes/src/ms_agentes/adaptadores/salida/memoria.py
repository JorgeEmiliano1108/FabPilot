"""Adaptadores de salida en memoria (TL-1, TL-3): mismo contrato que los reales, sin llamar a C-06, C-05 ni C-03.

Sirven para desarrollo y pruebas. Cumplen las mismas suites de contrato que los reales (tests/contrato).
"""
from datetime import datetime

from ...dominio.busqueda import coincide, palabras_de_busqueda
from ...dominio.maquina import PerfilDeMaquina
from ...dominio.peticion_al_modelo import datos_de_peticion
from ...dominio.modelos import LecturaResumen, ParoResumen, PropuestaDeDiagnostico, PropuestaDeRepuesto, Repuesto, Riesgo


class LectorDeLecturasMemoria:  # T-01
    def __init__(self):
        self._lecturas: list[tuple[int, int, LecturaResumen]] = []

    def sembrar(self, pyme_id: int, maquina_id: int, lectura: LecturaResumen) -> None:
        """Alta fuera del puerto: en producción las lecturas las escribe C-06."""
        self._lecturas.append((pyme_id, maquina_id, lectura))

    def leer(self, pyme_id: int, maquina_id: int, desde: datetime, hasta: datetime) -> list[LecturaResumen]:
        propias = [x for p, m, x in self._lecturas if (p, m) == (pyme_id, maquina_id) and desde <= x.marca_de_tiempo < hasta]
        return sorted(propias, key=lambda x: x.marca_de_tiempo, reverse=True)


class ConsultorDeRiesgoMemoria:  # T-02
    def __init__(self):
        self._riesgos: dict[tuple[int, int], Riesgo] = {}

    def sembrar(self, pyme_id: int, maquina_id: int, riesgo: Riesgo) -> None:
        self._riesgos[(pyme_id, maquina_id)] = riesgo

    def consultar(self, pyme_id: int, maquina_id: int) -> Riesgo | None:
        return self._riesgos.get((pyme_id, maquina_id))


class LectorDeHistorialParosMemoria:  # T-03
    def __init__(self):
        self._paros: list[tuple[int, int, ParoResumen]] = []

    def sembrar(self, pyme_id: int, maquina_id: int, paro: ParoResumen) -> None:
        self._paros.append((pyme_id, maquina_id, paro))

    def leer(self, pyme_id: int, maquina_id: int, desde: datetime) -> list[ParoResumen]:
        return [x for p, m, x in self._paros if (p, m) == (pyme_id, maquina_id) and x.inicio >= desde]


class LectorDePerfilMemoria:  # T-06
    """Ficha técnica sembrada a mano. Sin ficha devuelve None: la longevidad se calcula solo con datos reales."""

    def __init__(self):
        self._perfiles: dict[tuple[int, int], PerfilDeMaquina] = {}

    def sembrar(self, pyme_id: int, maquina_id: int, perfil: PerfilDeMaquina) -> None:
        self._perfiles[(pyme_id, maquina_id)] = perfil

    def leer_perfil(self, pyme_id: int, maquina_id: int) -> PerfilDeMaquina | None:
        return self._perfiles.get((pyme_id, maquina_id))


class BuscadorDeRepuestosMemoria:  # T-04
    def __init__(self):
        self._catalogo: list[tuple[int, Repuesto]] = []

    def sembrar(self, pyme_id: int, repuesto: Repuesto) -> None:
        self._catalogo.append((pyme_id, repuesto))

    def buscar(self, pyme_id: int, texto: str) -> list[Repuesto]:
        # DT-26: misma semántica que C-03 (palabras de 4+ letras, sin acentos ni mayúsculas).
        palabras = palabras_de_busqueda(texto)
        return [r for p, r in self._catalogo if p == pyme_id and coincide(r.nombre, palabras)]


class CreadorDeBorradoresMemoria:  # T-05
    ESTADO = "borrador"  # LLM06: el puerto no puede crear otra cosa

    def __init__(self):
        self.creados: list[tuple[str, int, int, int, int, str]] = []

    def crear(self, pyme_id: int, alerta_id: int, repuesto_id: int, cantidad: int) -> str:
        borrador_id = f"B-{len(self.creados) + 1}"
        self.creados.append((borrador_id, pyme_id, alerta_id, repuesto_id, cantidad, self.ESTADO))
        return borrador_id


class ModeloDeLenguajeMemoria:  # E-01
    """Determinista y sin proveedor: cita todos los IDs del contexto y elige el primer candidato. No sustituye a un LLM real."""

    def __init__(self):
        self.tokens_ultima_llamada = 0

    def diagnosticar(self, contexto: dict) -> PropuestaDeDiagnostico:
        datos = datos_de_peticion(contexto)
        ids = [x["id"] for x in datos.get("lecturas", [])] + [x["id"] for x in datos.get("paros", [])]
        self.tokens_ultima_llamada = 10 + len(ids)
        # causa fija de ejemplo: un LLM real la deduce de los datos
        return PropuestaDeDiagnostico(causa_probable="Desgaste del rodamiento del husillo", ids_citados=ids)

    def elegir_repuesto(self, contexto: dict, candidatos: list[Repuesto]) -> PropuestaDeRepuesto | None:
        self.tokens_ultima_llamada = 10 + len(candidatos)
        return PropuestaDeRepuesto(repuesto_id=candidatos[0].id, cantidad=1) if candidatos else None


class TrazadorMemoria:  # E-02
    def __init__(self):
        self.trazas: list[dict] = []

    def registrar(self, traza: dict) -> None:
        self.trazas.append(dict(traza))
