"""Adaptadores de salida en memoria (TL-1, TL-3): mismo contrato que los reales, sin llamar a C-06, C-05 ni C-03.

Sirven para desarrollo y pruebas. Cumplen las mismas suites de contrato que los reales (tests/contrato).
"""
import re
from datetime import datetime
from typing import Any

from ...dominio.modelos import Diagnostico, FragmentoDeConocimiento, LecturaResumen, ParoResumen, PropuestaDeConversacion, PropuestaDeDiagnostico, PropuestaDeRepuesto, Repuesto, Riesgo


class LectorDeLecturasMemoria:  # T-01
    def __init__(self) -> None:
        self._lecturas: list[tuple[int, int, LecturaResumen]] = []

    def sembrar(self, pyme_id: int, maquina_id: int, lectura: LecturaResumen) -> None:
        """Alta fuera del puerto: en producción las lecturas las escribe C-06."""
        self._lecturas.append((pyme_id, maquina_id, lectura))

    def leer(self, pyme_id: int, maquina_id: int, desde: datetime, hasta: datetime) -> list[LecturaResumen]:
        propias = [x for p, m, x in self._lecturas if (p, m) == (pyme_id, maquina_id) and desde <= x.marca_de_tiempo < hasta]
        return sorted(propias, key=lambda x: x.marca_de_tiempo, reverse=True)


class ConsultorDeRiesgoMemoria:  # T-02
    def __init__(self) -> None:
        self._riesgos: dict[tuple[int, int], Riesgo] = {}

    def sembrar(self, pyme_id: int, maquina_id: int, riesgo: Riesgo) -> None:
        self._riesgos[(pyme_id, maquina_id)] = riesgo

    def consultar(self, pyme_id: int, maquina_id: int) -> Riesgo | None:
        return self._riesgos.get((pyme_id, maquina_id))


class LectorDeHistorialParosMemoria:  # T-03
    def __init__(self) -> None:
        self._paros: list[tuple[int, int, ParoResumen]] = []

    def sembrar(self, pyme_id: int, maquina_id: int, paro: ParoResumen) -> None:
        self._paros.append((pyme_id, maquina_id, paro))

    def leer(self, pyme_id: int, maquina_id: int, desde: datetime) -> list[ParoResumen]:
        return [x for p, m, x in self._paros if (p, m) == (pyme_id, maquina_id) and x.inicio >= desde]


class BuscadorDeRepuestosMemoria:  # T-04
    def __init__(self) -> None:
        self._catalogo: list[tuple[int, Repuesto]] = []

    def sembrar(self, pyme_id: int, repuesto: Repuesto) -> None:
        self._catalogo.append((pyme_id, repuesto))

    def buscar(self, pyme_id: int, texto: str) -> list[Repuesto]:
        # [Supuesto] el grafo envía una frase: coincide el nombre que contiene alguna palabra de 4 letras o más (ver el contrato)
        palabras = {w for w in re.findall(r"\w+", texto.lower()) if len(w) >= 4}
        return [r for p, r in self._catalogo if p == pyme_id and any(w in r.nombre.lower() for w in palabras)]


class CreadorDeBorradoresMemoria:  # T-05
    ESTADO = "borrador"  # LLM06: el puerto no puede crear otra cosa

    def __init__(self) -> None:
        self.creados: list[tuple[str, int, int, int, int, str]] = []

    def crear(self, pyme_id: int, alerta_id: int, repuesto_id: int, cantidad: int) -> str:
        borrador_id = f"B-{len(self.creados) + 1}"
        self.creados.append((borrador_id, pyme_id, alerta_id, repuesto_id, cantidad, self.ESTADO))
        return borrador_id


class ModeloDeLenguajeMemoria:  # E-01
    """Determinista y sin proveedor: cita todos los IDs del contexto y elige el primer candidato. No sustituye a un LLM real."""

    def __init__(self) -> None:
        self.tokens_ultima_llamada = 0

    def diagnosticar(self, contexto: dict[str, Any]) -> PropuestaDeDiagnostico:
        ids = [x["id"] for x in contexto.get("lecturas", [])] + [x["id"] for x in contexto.get("paros", [])]
        self.tokens_ultima_llamada = 10 + len(ids)
        # causa fija de ejemplo: un LLM real la deduce de los datos
        return PropuestaDeDiagnostico(causa_probable="Desgaste del rodamiento del husillo", ids_citados=ids)

    def responder_conversacion(self, contexto: dict[str, Any]) -> PropuestaDeConversacion:
        permitidas = [str(c) for c in contexto.get("citas_permitidas", [])]
        self.tokens_ultima_llamada = 10 + len(permitidas)
        return PropuestaDeConversacion(
            respuesta="Según la evidencia disponible, revisa la ficha y las lecturas citadas.",
            citas=permitidas[:2],
        )

    def elegir_repuesto(self, contexto: dict[str, Any], candidatos: list[Repuesto]) -> PropuestaDeRepuesto | None:
        self.tokens_ultima_llamada = 10 + len(candidatos)
        return PropuestaDeRepuesto(repuesto_id=candidatos[0].id, cantidad=1) if candidatos else None


class BuscadorDeConocimientoMemoria:  # T-07: sin Manuales sembrados en desarrollo
    def buscar(self, *, pyme_id: int, marca: str, modelo: str, consulta: str) -> list[FragmentoDeConocimiento]:
        return []


class RegistroDeDiagnosticosMemoria:  # salida hacia C-03
    def __init__(self) -> None:
        self.guardados: list[dict[str, Any]] = []
        self.etapas: list[dict[str, Any]] = []

    def guardar(self, *, pyme_id: int, maquina_id: int, alerta_id: int, diagnostico: Diagnostico, traza_id: str) -> None:
        self.guardados.append(dict(pyme_id=pyme_id, maquina_id=maquina_id, alerta_id=alerta_id,
                                   diagnostico=diagnostico, traza_id=traza_id))

    def informar_etapa(self, *, pyme_id: int, maquina_id: int, alerta_id: int, traza_id: str, etapa: str) -> None:
        self.etapas.append(dict(pyme_id=pyme_id, maquina_id=maquina_id, alerta_id=alerta_id,
                                traza_id=traza_id, etapa=etapa))


class TrazadorMemoria:  # E-02
    def __init__(self) -> None:
        self.trazas: list[dict[str, Any]] = []

    def registrar(self, traza: dict[str, Any]) -> None:
        self.trazas.append(dict(traza))


class ProveedorDeNombresMemoria:
    """RNF-06: mismos nombres que `ClienteNucleo.nombres` para los datos sembrados.

    Sin C-03 en memoria, el conjunto vacío hacía que el enmascarado no enmascarara nada y las
    pruebas de privacidad pasaran por no tener nada que ocultar (DT-59).
    """

    def __init__(self) -> None:
        self._nombres: dict[int, set[str]] = {}

    def sembrar(self, pyme_id: int, nombre: str) -> None:
        self._nombres.setdefault(pyme_id, set()).add(nombre)

    def __call__(self, pyme_id: int) -> frozenset[str]:
        return frozenset(self._nombres.get(pyme_id, ()))
