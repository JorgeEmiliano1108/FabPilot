"""S9: longevidad determinista de la Máquina y sus componentes (RF-07, LLM09).

El modelo no calcula cifras: este módulo las calcula y marca `None` cuando falta el dato.
"""
from datetime import date, datetime, timedelta, timezone

from ms_agentes.dominio.maquina import Componente, PerfilDeMaquina, calcular_longevidad
from ms_agentes.dominio.modelos import ParoResumen

AHORA = datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc)


def perfil(**extra):
    datos = dict(id=7, nombre="Torno CNC 03", tipo="torno", fabricante="Haas", modelo="ST-20")
    datos.update(extra)
    return PerfilDeMaquina(**datos)


def paro(inicio, horas, tipo="no_planificado"):
    return ParoResumen(id=f"P-{inicio.day}", inicio=inicio, fin=inicio + timedelta(hours=horas), tipo=tipo, causa="x")


def test_sin_horas_ni_fecha_no_inventa_longevidad():
    l = calcular_longevidad(perfil(), [], AHORA)
    assert l.horas is None and l.edad_dias is None
    assert l.mtbf_horas is None and l.mttr_horas is None
    assert l.fuente_de_horas == "desconocido"


def test_calcula_edad_desde_la_puesta_en_marcha():
    l = calcular_longevidad(perfil(fecha_puesta_en_marcha=date(2024, 11, 23)), [], AHORA)
    assert l.edad_dias == 730


def test_vida_restante_y_desgaste_de_componente():
    c = Componente(id=1, nombre="Rodamiento husillo", horas_al_instalar=200, vida_util_horas=2000)
    l = calcular_longevidad(perfil(horas_de_operacion=1000, componentes=[c]), [], AHORA)
    d = l.componentes[0]
    assert d.horas_desde_instalacion == 800
    assert d.vida_restante_horas == 1200
    assert d.desgaste == 0.4 and d.agotado is False


def test_componente_agotado_no_da_vida_restante_negativa():
    c = Componente(id=1, nombre="Banda", horas_al_instalar=0, vida_util_horas=100)
    l = calcular_longevidad(perfil(horas_de_operacion=250, componentes=[c]), [], AHORA)
    d = l.componentes[0]
    assert d.vida_restante_horas == 0 and d.agotado is True
    assert d.desgaste == 2.5


def test_componente_sin_horas_no_calcula_desgaste():
    c = Componente(id=1, nombre="Bomba", vida_util_horas=1000)
    l = calcular_longevidad(perfil(horas_de_operacion=500, componentes=[c]), [], AHORA)
    d = l.componentes[0]
    assert d.horas_desde_instalacion is None and d.desgaste is None and d.agotado is None


def test_mtbf_cuenta_solo_paros_no_planificados_y_mttr_solo_los_cerrados():
    paros = [
        paro(AHORA - timedelta(days=10), 2),
        paro(AHORA - timedelta(days=5), 4),
        paro(AHORA - timedelta(days=2), 8, tipo="planificado"),
        ParoResumen(id="P-abierto", inicio=AHORA - timedelta(hours=1), fin=None, tipo="no_planificado", causa="x"),
    ]
    l = calcular_longevidad(perfil(horas_de_operacion=1000), paros, AHORA)
    assert round(l.mtbf_horas, 2) == 333.33  # 1000 h / 3 paros no planificados, incluido el abierto
    assert l.mttr_horas == 3    # (2 + 4) / 2 cerrados


def test_sin_paros_no_hay_mtbf_ni_mttr():
    l = calcular_longevidad(perfil(horas_de_operacion=1000), [], AHORA)
    assert l.mtbf_horas is None and l.mttr_horas is None


def test_proximo_mantenimiento_por_intervalo():
    c = Componente(id=1, nombre="Filtro", horas_al_instalar=0, vida_util_horas=1000, intervalo_mantenimiento_horas=250)
    l = calcular_longevidad(perfil(horas_de_operacion=600, componentes=[c]), [], AHORA)
    assert l.componentes[0].horas_para_mantenimiento == 150
