"""Grafo multiagente AG-01..AG-04 con LangGraph (ADR 0011). Adaptador de salida: implementa `EjecutorDeGrafo`.

Las reglas (topes, permisos por agente, límites de herramientas, enmascarado) viven en el dominio; aquí solo se cablean los nodos.
Supuesto: el enrutamiento del supervisor es determinista en el esqueleto; el texto de lecturas o paros nunca decide qué herramienta se usa.
"""
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from . import nododelgrafo
from ...dominio.controlador import ControlDeEjecucion
from ...dominio.herramientas import HerramientasDeAlerta
from ...dominio.limites import MAX_PASOS
from ...dominio.modelos import ContextoDeAlerta, Diagnostico, EstadoDiagnostico, ResultadoDeEjecucion
from ...dominio.privacidad import enmascarar

MAX_CAUSA = 200  # el texto libre de un paro se recorta antes de llegar al modelo


class Estado(TypedDict, total=False):
    siguiente: str
    lecturas: list
    paros: list
    riesgo: Any
    diagnostico: Diagnostico
    abastecimiento_hecho: bool
    borrador_id: str | None
    omitido_por_limite: bool


def _datos_para_el_modelo(estado: Estado) -> dict:
    """Solo IDs y datos técnicos (LLM02). El texto de usuario va dentro de «datos» y nunca como instrucción (LLM01)."""
    return enmascarar({
        "lecturas": [{"id": x.id, "valores": x.valores} for x in estado.get("lecturas", [])],
        "paros": [{"id": p.id, "tipo": p.tipo, "causa": p.causa[:MAX_CAUSA]} for p in estado.get("paros", [])],
        "riesgo": estado["riesgo"].model_dump() if estado.get("riesgo") else None,
    })


class EjecutorLangGraph:
    def __init__(self, modelo):
        self._modelo = modelo

    def ejecutar(self, contexto: ContextoDeAlerta, herramientas: HerramientasDeAlerta, control: ControlDeEjecucion, traza_id: str) -> ResultadoDeEjecucion:
        grafo = self._construir(herramientas, control)
        final = grafo.invoke({}, config={"recursion_limit": MAX_PASOS * 2 + 5})  # el tope real lo impone el dominio, no LangGraph
        diag = final.get("diagnostico") or Diagnostico(estado=EstadoDiagnostico.INCOMPLETO)
        return ResultadoDeEjecucion(diagnostico=diag, borrador_id=final.get("borrador_id"), pasos=control.pasos, traza_id=traza_id,
                                    borrador_omitido_por_limite=bool(final.get("omitido_por_limite")))

    def _construir(self, herr, control):
        # DT-79: los nodos son clases pequeñas con una interfaz; aquí solo se cablean.
        desde = nododelgrafo
        nodos = {
            "supervisor": desde.Supervisor(control),
            "monitor": desde.Monitor(herr, control),
            "diagnostico": desde.DiagnosticoNodo(herr, self._modelo, control),
            "abastecimiento": desde.Abastecimiento(herr, self._modelo, control),
        }
        g = StateGraph(Estado)
        for nombre, nodo in nodos.items():
            g.add_node(nombre, nodo)
        g.add_edge(START, "supervisor")
        g.add_conditional_edges("supervisor", lambda e: e["siguiente"], {"monitor": "monitor", "diagnostico": "diagnostico", "abastecimiento": "abastecimiento", "fin": END})
        for n in ("monitor", "diagnostico", "abastecimiento"):
            g.add_edge(n, "supervisor")
        return g.compile()
