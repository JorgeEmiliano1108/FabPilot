"""S4 · Plan de mantenimiento determinista: fecha de compra, tareas aprobadas y riesgo."""
from datetime import date

from aplicaciones.mantenimiento.plan import calcular_plan, sumar_meses

TAREAS = [
    {"tarea": "Cambiar aceite", "cada_cuanto": "6 meses", "meses": 6, "pagina": 14,
     "documento_id": 11, "hash_contenido": "h1", "fuente": "Manual VF-2"},
    {"tarea": "Revisar rodamiento", "cada_cuanto": "500 horas", "horas": 500, "pagina": 15,
     "documento_id": 11, "hash_contenido": "h1", "fuente": "Manual VF-2"},
]


def plan(**extra):
    datos = dict(maquina_id=7, marca="Haas", modelo="VF-2", fecha_compra=date(2026, 1, 1),
                 fecha_base=date(2026, 1, 1), tareas=TAREAS, nivel="bajo", hoy=date(2026, 5, 1))
    datos.update(extra)
    return calcular_plan(**datos)


def test_sumar_meses_respeta_fin_de_mes():
    assert sumar_meses(date(2026, 1, 31), 1) == date(2026, 2, 28)


def test_el_plan_calcula_fecha_y_estado_por_tarea():
    resultado = plan()
    aceite, rodamiento = resultado.tareas
    assert aceite.fecha_sugerida == date(2026, 7, 1) and aceite.estado == "al_dia"
    assert aceite.pagina == 14 and aceite.documento_id == 11 and aceite.origen == "manual"
    assert rodamiento.fecha_sugerida is None and rodamiento.estado == "sin_contador_de_horas"


def test_el_riesgo_alto_adelanta_la_fecha():
    assert plan(nivel="alto").tareas[0].fecha_sugerida < plan(nivel="bajo").tareas[0].fecha_sugerida
    assert plan(nivel="medio").tareas[0].fecha_sugerida < plan(nivel="bajo").tareas[0].fecha_sugerida


def test_estados_proximo_y_vencido():
    assert plan(hoy=date(2026, 6, 28)).tareas[0].estado == "proximo"
    assert plan(hoy=date(2026, 8, 1)).tareas[0].estado == "vencido"


def test_sin_fecha_de_compra_no_se_inventa():
    resultado = plan(fecha_compra=None, fecha_base=None)
    assert all(t.fecha_sugerida is None and t.estado == "sin_fecha_de_compra" for t in resultado.tareas)


def test_sin_conocimiento_aprobado_es_un_estado_valido():
    resultado = plan(tareas=[])
    assert resultado.estado_general == "sin_conocimiento_aprobado" and resultado.tareas == []


def test_la_fecha_base_puede_ser_el_ultimo_paro_planificado():
    resultado = plan(fecha_base=date(2026, 3, 1))
    assert resultado.tareas[0].fecha_sugerida == date(2026, 9, 1)


def test_una_tarea_legacy_con_cada_cuanto_tambien_se_calcula():
    tarea = [{"tarea": "Lubricar", "cada_cuanto": "3 meses", "fuente": "Ficha"}]
    assert plan(tareas=tarea, hoy=date(2026, 1, 1)).tareas[0].fecha_sugerida == date(2026, 4, 1)
