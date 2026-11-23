"""S9: un solo constructor del contexto que ve el modelo, con la Máquina y su longevidad."""
import json
from datetime import date, datetime, timezone

from ms_agentes.dominio.contexto_de_diagnostico import construir_contexto_del_modelo
from ms_agentes.dominio.maquina import Componente, PerfilDeMaquina
from ms_agentes.dominio.modelos import LecturaResumen, ParoResumen, Riesgo

AHORA = datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc)
PERFIL = PerfilDeMaquina(
    id=7, nombre="Torno CNC 03", tipo="torno", fabricante="Haas", modelo="ST-20",
    numero_serie="SN-SECRETO-123", fecha_puesta_en_marcha=date(2024, 11, 23), horas_de_operacion=1000,
    componentes=[Componente(id=1, nombre="Rodamiento husillo", horas_al_instalar=200, vida_util_horas=2000)],
)
ESTADO = {
    "lecturas": [LecturaResumen(id="L-1", marca_de_tiempo=AHORA, valores={"vibracion_mm_s": 7.8})],
    "paros": [ParoResumen(id="P-1", inicio=AHORA, fin=AHORA, tipo="no_planificado", causa="Ruido")],
    "riesgo": Riesgo(valor=0.82, umbral=0.70),
}


def test_incluye_fabricante_modelo_y_longevidad():
    ctx = construir_contexto_del_modelo(ESTADO, PERFIL, ahora=AHORA)
    assert ctx["maquina"]["fabricante"] == "Haas" and ctx["maquina"]["modelo"] == "ST-20"
    assert ctx["maquina"]["longevidad"]["horas"] == 1000
    assert ctx["maquina"]["longevidad"]["componentes"][0]["desgaste"] == 0.4


def test_el_numero_de_serie_nunca_llega_al_modelo():
    ctx = construir_contexto_del_modelo(ESTADO, PERFIL, ahora=AHORA)
    assert "SN-SECRETO-123" not in json.dumps(ctx)
    assert "numero_serie" not in ctx["maquina"]


def test_sin_perfil_el_contexto_sigue_siendo_el_tecnico():
    ctx = construir_contexto_del_modelo(ESTADO, None, ahora=AHORA)
    assert set(ctx) == {"lecturas", "paros", "riesgo"}


def test_la_causa_del_paro_se_recorta_y_se_enmascara():
    estado = {**ESTADO, "paros": [ParoResumen(id="P-1", inicio=AHORA, fin=AHORA, tipo="no_planificado",
                                              causa="Avisar a marco.diaz@metalbajio.mx " + "x" * 300)]}
    ctx = construir_contexto_del_modelo(estado, PERFIL, ahora=AHORA)
    causa = ctx["paros"][0]["causa"]
    assert "[correo]" in causa and len(causa) <= 200
