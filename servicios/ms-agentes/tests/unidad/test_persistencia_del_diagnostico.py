"""El resultado del grafo se entrega a C-03 (S10): la Evidencia viaja con foto legible y enmascarada."""
from ms_agentes.adaptadores.salida.grafo_langgraph import EjecutorLangGraph
from ms_agentes.adaptadores.salida.modelo_y_trazas import TrazadorEnLog
from ms_agentes.dominio.casos_de_uso import EjecutarDiagnostico
from ms_agentes.dominio.controlador import ControlDeEjecucion
from ms_agentes.dominio.herramientas import HerramientasDeAlerta

from tests.integracion.test_grafo import AHORA, CTX, Modelo, Mundo, Trazador


class RegistroMemoria:
    def __init__(self):
        self.guardados = []
        self.etapas = []

    def guardar(self, *, pyme_id, maquina_id, alerta_id, diagnostico, traza_id):
        self.guardados.append(dict(pyme_id=pyme_id, maquina_id=maquina_id, alerta_id=alerta_id,
                                   diagnostico=diagnostico, traza_id=traza_id))

    def informar_etapa(self, *, pyme_id, maquina_id, alerta_id, traza_id, etapa):
        self.etapas.append(dict(pyme_id=pyme_id, maquina_id=maquina_id, alerta_id=alerta_id,
                                traza_id=traza_id, etapa=etapa))


def armar(mundo, modelo, registro, trazador=None):
    proveedor = lambda _: frozenset()
    return EjecutarDiagnostico(
        EjecutorLangGraph(modelo, proveedor), trazador or Trazador(),
        lambda ctx: HerramientasDeAlerta(ctx, mundo, mundo, mundo, mundo, mundo, ahora=lambda: AHORA),
        registro=registro, fabrica_de_control=ControlDeEjecucion, nombres_a_enmascarar=proveedor,
    )


def test_el_resultado_se_entrega_con_la_evidencia_legible():
    registro = RegistroMemoria()
    resultado = armar(Mundo(), Modelo(), registro)(CTX)

    assert len(registro.guardados) == 1
    guardado = registro.guardados[0]
    assert (guardado["pyme_id"], guardado["maquina_id"], guardado["alerta_id"]) == (1, 7, 42)
    assert guardado["traza_id"] == resultado.traza_id
    assert guardado["diagnostico"].estado == resultado.diagnostico.estado
    assert [(c.referencia, c.tipo, c.resumen) for c in guardado["diagnostico"].evidencia_detalle] == [
        ("L-20481", "lectura", "vibracion_mm_s 7.8"),
        ("P-318", "paro", "Ruido en husillo"),
    ]


def test_las_etapas_informadas_son_reales_y_terminan_antes_de_guardar():
    registro = RegistroMemoria()
    resultado = armar(Mundo(), Modelo(), registro)(CTX)

    assert [e["etapa"] for e in registro.etapas] == ["leyendo_datos", "redactando", "persistiendo"]
    assert all(e["traza_id"] == resultado.traza_id for e in registro.etapas)
    assert all(e["pyme_id"] == 1 and e["maquina_id"] == 7 and e["alerta_id"] == 42 for e in registro.etapas)


def test_la_traza_en_logs_consultable_incluye_las_etapas_reales(caplog):
    import json
    import logging

    caplog.set_level(logging.INFO, logger="trazas")
    armar(Mundo(), Modelo(), RegistroMemoria(), TrazadorEnLog())(CTX)

    [linea] = [r.getMessage() for r in caplog.records if r.name == "trazas"]
    traza = json.loads(linea)
    assert traza["etapas"] == ["leyendo_datos", "redactando", "persistiendo"]
    assert traza["estado"] == "completo" and "Laura" not in linea


def test_tambien_se_entrega_un_resultado_incompleto():
    registro = RegistroMemoria()
    armar(Mundo(), Modelo(ids=("L-99999",)), registro)(CTX)

    assert len(registro.guardados) == 1
    assert registro.guardados[0]["diagnostico"].estado.value == "incompleto"


def test_fallar_la_entrega_no_rompe_la_respuesta(caplog):
    class RegistroQueFalla:
        def guardar(self, **_):
            raise OSError("C-03 no responde")

    import logging
    with caplog.at_level(logging.ERROR):
        resultado = armar(Mundo(), Modelo(), RegistroQueFalla())(CTX)

    assert resultado.diagnostico.estado.value == "completo"
    assert any("diagnostico_no_persistido" in r.message for r in caplog.records)
