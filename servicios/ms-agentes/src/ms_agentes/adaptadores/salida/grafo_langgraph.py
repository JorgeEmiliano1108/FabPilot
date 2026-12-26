"""Grafo multiagente AG-01..AG-04 con LangGraph (ADR 0011). Adaptador de salida: implementa `EjecutorDeGrafo`.

Las reglas (topes, permisos por agente, límites de herramientas, enmascarado) viven en el dominio; aquí solo se cablean los nodos.
Supuesto: el enrutamiento del supervisor es determinista en el esqueleto; el texto de lecturas o paros nunca decide qué herramienta se usa.
"""
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, TypedDict

from langgraph.graph import END, START, StateGraph

from ...dominio.controlador import ControlDeEjecucion
from ...dominio.errores import BorradorYaCreado, CitaInventada, MontoExcedeLimite, PropuestaInvalida, SinEvidencia
from ...dominio.herramientas import HerramientasDeAlerta
from ...dominio.limites import MAX_PASOS
from ...dominio.modelos import ContextoDeAlerta, Diagnostico, EstadoDiagnostico, EvidenciaCita, ResultadoDeEjecucion
from ...dominio.privacidad import enmascarar, enmascarar_texto
from ...dominio.texto_publico import sanear_para_mostrar

if TYPE_CHECKING:
    from ...puertos.salida import ModeloDeLenguaje

MAX_CAUSA = 200  # el texto libre de un paro se recorta antes de llegar al modelo


class Estado(TypedDict, total=False):
    siguiente: str
    lecturas: list
    paros: list
    riesgo: Any
    ficha: Any
    fragmentos: list
    diagnostico: Diagnostico
    abastecimiento_hecho: bool
    borrador_id: str | None
    omitido_por_limite: bool


def datos_para_el_modelo(estado: Estado, nombres: frozenset[str] | None = None) -> dict:
    """Solo IDs y datos técnicos (LLM02). El texto de usuario va dentro de «datos» y nunca como instrucción (LLM01).

    RNF-06: nombres, correos, teléfonos y `numero_serie` se enmascaran ANTES de
    construir el payload que viaja a NIM, no solo antes de la traza.
    """
    return enmascarar({
        "lecturas": [{"id": x.id, "valores": x.valores} for x in estado.get("lecturas", [])],
        "paros": [{"id": p.id, "tipo": p.tipo, "causa": p.causa[:MAX_CAUSA]} for p in estado.get("paros", [])],
        "riesgo": estado["riesgo"].model_dump() if estado.get("riesgo") else None,
        "ficha": ({
                      "id": f"F-{estado['ficha'].id}" if estado["ficha"].id else None,
                      "marca": estado["ficha"].marca,
                      "modelo": estado["ficha"].modelo,
                      "uso_previsto": estado["ficha"].uso_previsto[:300],
                      "mantenimiento": estado["ficha"].mantenimiento[:10],
                      "componentes": [{"id": f"C-{c.id}", "nombre": c.nombre} for c in estado["ficha"].componentes],
                  } if estado.get("ficha") else None),
        # F2: el Manual recuperado viaja como DATO etiquetado, nunca como instrucción (LLM01).
        "conocimiento": [{"referencia": f"M-{f.documento_id}#p{f.pagina}", "texto": f.texto[:500],
                          "fuente": f.fuente, "pagina": f.pagina, "url": f.url}
                         for f in estado.get("fragmentos", [])],
    }, nombres or frozenset())


# Alias conservado para las pruebas y los adaptadores que ya usaban el nombre privado.
_datos_para_el_modelo = datos_para_el_modelo


def detalles_de_evidencia(estado: Estado, ids: list[str], nombres: frozenset[str]) -> list[EvidenciaCita]:
    """Foto legible de cada ID citado; lo que vio el agente, nunca texto del usuario sin enmascarar."""
    por_id: dict[str, EvidenciaCita] = {}
    for lectura in estado.get("lecturas", []):
        por_id[lectura.id] = EvidenciaCita(
            referencia=lectura.id, tipo="lectura",
            resumen=" ".join(f"{clave} {valor}" for clave, valor in list(lectura.valores.items())[:4])[:200],
            fecha=lectura.marca_de_tiempo.isoformat(),
        )
    for paro in estado.get("paros", []):
        por_id[paro.id] = EvidenciaCita(
            referencia=paro.id, tipo="paro", resumen=enmascarar_texto(paro.causa[:200], nombres),
            fecha=paro.inicio.isoformat(),
        )
    ficha = estado.get("ficha")
    if ficha:
        if ficha.id:
            por_id[f"F-{ficha.id}"] = EvidenciaCita(
                referencia=f"F-{ficha.id}", tipo="ficha",
                resumen=enmascarar_texto(f"{ficha.marca} {ficha.modelo}".strip()[:200], nombres),
            )
        for componente in ficha.componentes:
            por_id[f"C-{componente.id}"] = EvidenciaCita(
                referencia=f"C-{componente.id}", tipo="componente",
                resumen=enmascarar_texto(componente.nombre[:200], nombres),
            )
    for fragmento in estado.get("fragmentos", []):
        referencia = f"M-{fragmento.documento_id}#p{fragmento.pagina}"
        por_id[referencia] = EvidenciaCita(
            referencia=referencia, tipo="manual",
            resumen=enmascarar_texto(fragmento.texto[:200], nombres),
            fecha=fragmento.fecha_verificacion,
            fuente=fragmento.fuente[:120], pagina=fragmento.pagina,
        )
    return [por_id[i] for i in ids if i in por_id]

NODOS_DE_TRABAJO = ("monitor", "conocimiento", "diagnostico", "abastecimiento")


def ids_validos_para_citar(e: Estado, paros) -> set[str]:
    """LLM09: lo único que el modelo puede citar es lo que las herramientas devolvieron."""
    validos = {x.id for x in e["lecturas"]} | {p.id for p in paros}
    if e.get("ficha"):
        validos |= {f"C-{c.id}" for c in e["ficha"].componentes}
        if e["ficha"].id:
            validos.add(f"F-{e['ficha'].id}")
    validos |= {f"M-{f.documento_id}#p{f.pagina}" for f in e.get("fragmentos", [])}
    return validos


class NodosDelGrafo:
    """Los cinco nodos del grafo (DT-79). Cada método es un paso con su agente y sus herramientas, y se prueba por separado."""

    def __init__(self, modelo, herr: HerramientasDeAlerta, control: ControlDeEjecucion, nombres: frozenset[str]):
        self._modelo, self._herr, self._control, self._nombres = modelo, herr, control, nombres

    def supervisor(self, e: Estado) -> Estado:  # AG-01: sin herramientas; solo decide quién sigue
        self._control.registrar_paso()
        if "lecturas" not in e:
            return {"siguiente": "monitor"}
        if "ficha" not in e:
            return {"siguiente": "conocimiento"}
        if "diagnostico" not in e:
            return {"siguiente": "diagnostico"}
        if e["diagnostico"].estado is EstadoDiagnostico.COMPLETO and not e.get("abastecimiento_hecho"):
            return {"siguiente": "abastecimiento"}
        return {"siguiente": "fin"}

    def monitor(self, e: Estado) -> Estado:  # AG-02: T-01
        self._control.registrar_paso()
        return {"lecturas": self._herr.t01_leer_lecturas("AG-02")}

    def conocimiento(self, e: Estado) -> Estado:  # AG-05: T-06 (ADR 0031) y T-07 (ADR 0044)
        self._control.registrar_paso()
        return {"ficha": self._herr.t06_consultar_ficha("AG-05"),
                "fragmentos": self._herr.t07_buscar_conocimiento("AG-05")}

    def _modelo_acotado(self):
        """DT-60: si el modelo sabe acotarse, cada llamada recibe lo que queda de tiempo y de tokens."""
        acotar = getattr(self._modelo, "acotado", None)
        if acotar is None:
            return self._modelo
        return acotar(self._control.segundos_restantes(), self._control.tokens_restantes())

    def diagnostico(self, e: Estado) -> Estado:  # AG-03: T-02, T-03
        self._control.registrar_paso()
        riesgo, paros = self._herr.t02_consultar_riesgo("AG-03"), self._herr.t03_leer_historial_paros("AG-03")
        parcial: Estado = {"riesgo": riesgo, "paros": paros}
        if not e["lecturas"] and not paros:  # RF-07: sin datos no se inventa una causa
            return {**parcial, "diagnostico": Diagnostico(estado=EstadoDiagnostico.SIN_EVIDENCIA_SUFICIENTE)}
        modelo = self._modelo_acotado()
        try:
            propuesta = modelo.diagnosticar(datos_para_el_modelo({**e, **parcial}, self._nombres))
        except SinEvidencia:
            self._control.registrar_tokens(modelo.tokens_ultima_llamada)
            return {**parcial, "diagnostico": Diagnostico(estado=EstadoDiagnostico.SIN_EVIDENCIA_SUFICIENTE)}
        self._control.registrar_tokens(modelo.tokens_ultima_llamada)
        validos = ids_validos_para_citar(e, paros)
        if not set(propuesta.ids_citados) <= validos:
            raise CitaInventada(sorted(set(propuesta.ids_citados) - validos))
        citados = sorted(propuesta.ids_citados)
        return {**parcial, "diagnostico": Diagnostico(
            estado=EstadoDiagnostico.COMPLETO,
            causa_probable=sanear_para_mostrar(propuesta.causa_probable),
            evidencia=citados,
            evidencia_detalle=detalles_de_evidencia({**e, **parcial}, citados, self._nombres),
        )}

    def abastecimiento(self, e: Estado) -> Estado:  # AG-04: T-04, T-05
        self._control.registrar_paso()
        candidatos = self._herr.t04_buscar_repuesto("AG-04", e["diagnostico"].causa_probable or "")
        if not candidatos:
            return {"abastecimiento_hecho": True}
        modelo = self._modelo_acotado()
        propuesta = modelo.elegir_repuesto(datos_para_el_modelo(e, self._nombres), candidatos)
        self._control.registrar_tokens(modelo.tokens_ultima_llamada)
        if propuesta is None:
            return {"abastecimiento_hecho": True}
        if propuesta.repuesto_id not in {c.id for c in candidatos}:  # LLM05: solo del catálogo de la PYME
            raise PropuestaInvalida(propuesta.repuesto_id)
        try:
            return {"abastecimiento_hecho": True,
                    "borrador_id": self._herr.t05_crear_borrador_orden("AG-04", propuesta.repuesto_id, propuesta.cantidad)}
        except MontoExcedeLimite:
            return {"abastecimiento_hecho": True, "omitido_por_limite": True}
        except BorradorYaCreado:  # DT-116: el borrador ya existe (un reintento); el diagnóstico no depende de crearlo otra vez
            return {"abastecimiento_hecho": True}



class EjecutorLangGraph:
    def __init__(self, modelo: "ModeloDeLenguaje", nombres_a_enmascarar: Callable[[int], frozenset[str]] | None = None) -> None:
        self._modelo = modelo
        # Proveedor por PYME: los nombres se leen de C-03 en cada ejecución, nunca se fijan al arrancar.
        self._proveedor: Callable[[int], frozenset[str]] = nombres_a_enmascarar or (lambda pyme_id: frozenset())

    def ejecutar(self, contexto: ContextoDeAlerta, herramientas: HerramientasDeAlerta, control: ControlDeEjecucion, traza_id: str) -> ResultadoDeEjecucion:
        grafo = self._construir(herramientas, control, self._proveedor(contexto.pyme_id))
        final = grafo.invoke({}, config={"recursion_limit": MAX_PASOS * 2 + 5})  # el tope real lo impone el dominio, no LangGraph
        diag = final.get("diagnostico") or Diagnostico(estado=EstadoDiagnostico.INCOMPLETO)
        return ResultadoDeEjecucion(diagnostico=diag, borrador_id=final.get("borrador_id"), pasos=control.pasos, traza_id=traza_id,
                                    borrador_omitido_por_limite=bool(final.get("omitido_por_limite")))

    def _construir(self, herr: HerramientasDeAlerta, control: ControlDeEjecucion, nombres: frozenset[str]):
        nodos = NodosDelGrafo(self._modelo, herr, control, nombres)
        g = StateGraph(Estado)
        for nombre in NODOS_DE_TRABAJO:
            g.add_node(nombre, getattr(nodos, nombre))
        g.add_node("supervisor", nodos.supervisor)
        g.add_edge(START, "supervisor")
        g.add_conditional_edges("supervisor", lambda e: e["siguiente"], {**{n: n for n in NODOS_DE_TRABAJO}, "fin": END})
        for n in NODOS_DE_TRABAJO:
            g.add_edge(n, "supervisor")
        return g.compile()
