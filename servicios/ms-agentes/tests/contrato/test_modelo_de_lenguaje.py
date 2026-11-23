"""Contrato de ModeloDeLenguaje (E-01, TL-2). El dominio revalida lo que el modelo propone (LLM05, LLM09), pero un adaptador
correcto ya no debe proponer lo que no existe. El adaptador real aún no existe: ModeloNoConfigurado falla a propósito (D-05)."""
from ms_agentes.dominio.modelos import Repuesto
from ms_agentes.dominio.peticion_al_modelo import construir_peticion

CONTEXTO = construir_peticion({
    "lecturas": [{"id": "L-20481", "valores": {"vibracion_mm_s": 7.8}}],
    "paros": [{"id": "P-318", "tipo": "no_planificado", "causa": "Ruido en husillo"}],
    "riesgo": {"valor": 0.82, "umbral": 0.70},
}).model_dump()
RODAMIENTO = Repuesto(id=5, nombre="Rodamiento 6205-2RS", precio=1250.0)
FILTRO = Repuesto(id=6, nombre="Filtro de aceite", precio=180.0)


def test_el_diagnostico_cita_solo_ids_presentes_en_el_contexto(fabrica_modelo):
    propuesta = fabrica_modelo.modelo().diagnosticar(CONTEXTO)
    assert propuesta.ids_citados and set(propuesta.ids_citados) <= {"L-20481", "P-318"}


def test_declara_los_tokens_consumidos_por_la_llamada(fabrica_modelo):
    modelo = fabrica_modelo.modelo()
    modelo.diagnosticar(CONTEXTO)
    assert isinstance(modelo.tokens_ultima_llamada, int) and modelo.tokens_ultima_llamada > 0


def test_propone_solo_un_repuesto_de_los_candidatos(fabrica_modelo):
    propuesta = fabrica_modelo.modelo().elegir_repuesto(CONTEXTO, [RODAMIENTO, FILTRO])
    assert propuesta is None or propuesta.repuesto_id in {RODAMIENTO.id, FILTRO.id}


def test_sin_candidatos_no_propone_ningun_repuesto(fabrica_modelo):
    assert fabrica_modelo.modelo().elegir_repuesto(CONTEXTO, []) is None
