"""Contrato de EjecutorDeGrafo (TL-2). Un solo adaptador (EjecutorLangGraph, ADR 0011) con herramientas y modelo de memoria.

Cubre los topes de RNF-07 a nivel del puerto: el ejecutor los propaga como LimiteExcedido y EjecutarDiagnostico los traduce a «incompleto».
"""
from datetime import datetime, timedelta, timezone

import pytest

from ms_agentes.adaptadores.salida.grafo_langgraph import EjecutorLangGraph
from ms_agentes.dominio.controlador import ControlDeEjecucion
from ms_agentes.dominio.errores import LimiteExcedido
from ms_agentes.dominio.herramientas import PuertosDeHerramientas
from ms_agentes.dominio.modelos import ContextoDeAlerta, EstadoDiagnostico, Riesgo
from tests.contrato.conftest import FabricaMemoria, lectura, paro

AHORA = datetime(2026, 10, 25, 14, 0, tzinfo=timezone.utc)
CTX = ContextoDeAlerta(pyme_id=1, maquina_id=7, alerta_id=42)


def mundo(con_datos: bool = True):
    f = FabricaMemoria()
    herramientas = PuertosDeHerramientas(f.lecturas(*([(1, 7, lectura(20481, AHORA - timedelta(hours=1)))] if con_datos else [])),
        f.riesgo((1, 7, Riesgo(valor=0.82, umbral=0.70))),
        f.paros(*([(1, 7, paro(318, AHORA - timedelta(days=10)))] if con_datos else [])),
        ahora=lambda: AHORA,
    ).para(CTX)
    return f, herramientas, EjecutorLangGraph(f.modelo())


def test_devuelve_la_traza_recibida_y_los_pasos_que_conto_el_control():
    _, herramientas, ejecutor = mundo()
    control = ControlDeEjecucion()
    resultado = ejecutor.ejecutar(CTX, herramientas, control, "traza-1")
    assert resultado.traza_id == "traza-1" and resultado.pasos == control.pasos > 0


def test_sin_datos_no_hay_diagnostico_ni_borrador():
    f, herramientas, ejecutor = mundo(con_datos=False)
    resultado = ejecutor.ejecutar(CTX, herramientas, ControlDeEjecucion(), "t")
    assert resultado.diagnostico.estado is EstadoDiagnostico.SIN_EVIDENCIA_SUFICIENTE
    assert resultado.diagnostico.causa_probable is None


@pytest.mark.parametrize("control,motivo", [(lambda: ControlDeEjecucion(max_pasos=3), "pasos"), (lambda: ControlDeEjecucion(max_tokens=5), "tokens")])
def test_un_tope_de_rnf07_interrumpe_la_ejecucion(control, motivo):
    _, herramientas, ejecutor = mundo()
    with pytest.raises(LimiteExcedido, match=motivo):
        ejecutor.ejecutar(CTX, herramientas, control(), "t")


def test_el_grafo_acota_cada_llamada_al_modelo_con_el_presupuesto_restante():
    """DT-60: un modelo que sabe acotarse recibe el tiempo y los tokens que le quedan a la ejecución."""
    recibido = []
    _, herramientas, ejecutor = mundo()
    base = ejecutor._modelo

    class Acotable:
        tokens_ultima_llamada = 7

        def acotado(self, segundos, tokens):
            recibido.append((segundos, tokens))
            return self

        def diagnosticar(self, contexto):
            return base.diagnosticar(contexto)

    ejecutor._modelo = Acotable()
    control = ControlDeEjecucion(max_segundos=60, max_tokens=1000)
    ejecutor.ejecutar(CTX, herramientas, control, "t")
    assert len(recibido) == 1 and all(0 < s <= 60 for s, _ in recibido)
    assert [t for _, t in recibido] == [1000]
