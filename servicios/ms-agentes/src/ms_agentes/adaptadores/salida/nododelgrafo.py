"""DT-79: nodos del grafo multiagente como clases pequeñas (ADR 0022/0011, R14).

Cada nodo es un módulo profundo con una interfaz (`__call__(estado) -> estado`). `EjecutorLangGraph` solo los
registra: aquí no hay lógica de enrutamiento ni de grafos, y el archivo del adaptador deja de tener cierres de
54 líneas. Las reglas siguen viviendo en el dominio (topes, permisos, LLM01/05/09).
"""
from ...dominio.privacidad import enmascarar
from ...dominio.errores import CitaInventada, MontoExcedeLimite, PropuestaInvalida
from ...dominio.modelos import Diagnostico, EstadoDiagnostico
from ...dominio.peticion_al_modelo import construir_peticion

MAX_CAUSA = 200


def datos_para_el_modelo(estado) -> dict:
    return enmascarar({
        "lecturas": [{"id": x.id, "valores": x.valores} for x in estado.get("lecturas", [])],
        "paros": [{"id": p.id, "tipo": p.tipo, "causa": p.causa[:MAX_CAUSA]} for p in estado.get("paros", [])],
        "riesgo": estado["riesgo"].model_dump() if estado.get("riesgo") else None,
    })


class Supervisor:
    """AG-01: sin herramientas; solo decide quién sigue."""

    def __init__(self, control):
        self._control = control

    def __call__(self, e):
        self._control.registrar_paso()
        if "lecturas" not in e:
            return {"siguiente": "monitor"}
        if "diagnostico" not in e:
            return {"siguiente": "diagnostico"}
        if e["diagnostico"].estado is EstadoDiagnostico.COMPLETO and not e.get("abastecimiento_hecho"):
            return {"siguiente": "abastecimiento"}
        return {"siguiente": "fin"}


class Monitor:
    """AG-02: T-01."""

    def __init__(self, herramientas, control):
        self._h, self._control = herramientas, control

    def __call__(self, e):
        self._control.registrar_paso()
        return {"lecturas": self._h.t01_leer_lecturas("AG-02")}


class DiagnosticoNodo:
    """AG-03: T-02 y T-03."""

    def __init__(self, herramientas, modelo, control):
        self._h, self._modelo, self._control = herramientas, modelo, control

    def __call__(self, e):
        self._control.registrar_paso()
        riesgo, paros = self._h.t02_consultar_riesgo("AG-03"), self._h.t03_leer_historial_paros("AG-03")
        parcial = {"riesgo": riesgo, "paros": paros}
        if not e["lecturas"] and not paros:
            return {**parcial, "diagnostico": Diagnostico(estado=EstadoDiagnostico.SIN_EVIDENCIA_SUFICIENTE)}
        propuesta = self._modelo.diagnosticar(construir_peticion(datos_para_el_modelo({**e, **parcial})).model_dump())
        self._control.registrar_tokens(self._modelo.tokens_ultima_llamada)
        # RF-07: «sin datos suficientes» también es cuando hay datos pero no explican la alerta.
        if propuesta.sin_evidencia_suficiente or not propuesta.ids_citados:
            return {**parcial, "diagnostico": Diagnostico(estado=EstadoDiagnostico.SIN_EVIDENCIA_SUFICIENTE)}
        validos = {x.id for x in e["lecturas"]} | {p.id for p in paros}
        if not set(propuesta.ids_citados) <= validos:
            raise CitaInventada(sorted(set(propuesta.ids_citados) - validos))
        return {**parcial, "diagnostico": Diagnostico(estado=EstadoDiagnostico.COMPLETO,
                causa_probable=propuesta.causa_probable, evidencia=sorted(propuesta.ids_citados))}


class Abastecimiento:
    """AG-04: T-04 y T-05."""

    def __init__(self, herramientas, modelo, control):
        self._h, self._modelo, self._control = herramientas, modelo, control

    def __call__(self, e):
        from ...dominio.busqueda import palabras_de_busqueda
        from ...dominio.privacidad import sanear_para_busqueda
        self._control.registrar_paso()
        causa = sanear_para_busqueda(e["diagnostico"].causa_probable or "")
        candidatos = self._h.t04_buscar_repuesto("AG-04", " ".join(palabras_de_busqueda(causa)))
        if not candidatos:
            return {"abastecimiento_hecho": True}
        propuesta = self._modelo.elegir_repuesto(construir_peticion(datos_para_el_modelo(e)).model_dump(), candidatos)
        self._control.registrar_tokens(self._modelo.tokens_ultima_llamada)
        if propuesta is None:
            return {"abastecimiento_hecho": True}
        if propuesta.repuesto_id not in {c.id for c in candidatos}:
            raise PropuestaInvalida(propuesta.repuesto_id)
        try:
            return {"abastecimiento_hecho": True,
                    "borrador_id": self._h.t05_crear_borrador_orden("AG-04", propuesta.repuesto_id, propuesta.cantidad)}
        except MontoExcedeLimite:
            return {"abastecimiento_hecho": True, "omitido_por_limite": True}
