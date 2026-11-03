"""TL-3: el arranque elige los adaptadores por clave de configuración; el dominio no ramifica por proveedor."""
from datetime import datetime, timedelta, timezone

import pytest

from ms_agentes.adaptadores.salida import memoria
from ms_agentes.adaptadores.salida.clientes_http import ClientePrediccion, ClienteTelemetria, NucleoPendiente
from ms_agentes.adaptadores.salida.grafo_langgraph import EjecutorLangGraph
from ms_agentes.adaptadores.salida.modelo_y_trazas import ModeloNoConfigurado, TrazadorEnLog
from ms_agentes.arranque.principal import crear_adaptadores
from ms_agentes.dominio.casos_de_uso import EjecutarDiagnostico
from ms_agentes.dominio.herramientas import HerramientasDeAlerta
from ms_agentes.dominio.modelos import ContextoDeAlerta, EstadoDiagnostico, LecturaResumen, ParoResumen, Repuesto, Riesgo

AHORA = datetime(2026, 10, 25, 14, 0, tzinfo=timezone.utc)


def test_la_clave_memoria_entrega_los_adaptadores_de_memoria():
    a = crear_adaptadores("memoria")
    assert isinstance(a.lecturas, memoria.LectorDeLecturasMemoria) and isinstance(a.riesgo, memoria.ConsultorDeRiesgoMemoria)
    assert isinstance(a.paros, memoria.LectorDeHistorialParosMemoria) and isinstance(a.repuestos, memoria.BuscadorDeRepuestosMemoria)
    assert isinstance(a.borradores, memoria.CreadorDeBorradoresMemoria) and isinstance(a.modelo, memoria.ModeloDeLenguajeMemoria)
    assert isinstance(a.trazador, memoria.TrazadorMemoria)


def test_la_clave_http_entrega_los_adaptadores_actuales_sin_conectar(monkeypatch):
    monkeypatch.setenv("CLAVE_SA_02", "k2" * 20)
    monkeypatch.delenv("LANGSMITH_API_KEY", raising=False)
    a = crear_adaptadores("http")
    assert isinstance(a.lecturas, ClienteTelemetria) and isinstance(a.riesgo, ClientePrediccion)
    assert isinstance(a.paros, NucleoPendiente) and a.paros is a.repuestos is a.borradores
    assert isinstance(a.modelo, ModeloNoConfigurado) and isinstance(a.trazador, TrazadorEnLog)


def test_una_clave_desconocida_falla_nombrando_las_validas():
    with pytest.raises(RuntimeError, match="http.*memoria|memoria.*http"):
        crear_adaptadores("autogen")


def test_el_mismo_dominio_diagnostica_con_todos_los_adaptadores_de_memoria():
    a = crear_adaptadores("memoria")
    a.lecturas.sembrar(1, 7, LecturaResumen(id="L-1", marca_de_tiempo=AHORA - timedelta(hours=1), valores={"vibracion_mm_s": 7.8}))
    a.riesgo.sembrar(1, 7, Riesgo(valor=0.82, umbral=0.70))
    a.paros.sembrar(1, 7, ParoResumen(id="P-318", inicio=AHORA - timedelta(days=10), fin=None, tipo="no_planificado", causa="Ruido en husillo"))
    a.repuestos.sembrar(1, Repuesto(id=5, nombre="Rodamiento 6205-2RS", precio=1250.0))
    ejecutar = EjecutarDiagnostico(EjecutorLangGraph(a.modelo), a.trazador,
                                   lambda ctx: HerramientasDeAlerta(ctx, a.lecturas, a.riesgo, a.paros, a.repuestos, a.borradores, ahora=lambda: AHORA))

    resultado = ejecutar(ContextoDeAlerta(pyme_id=1, maquina_id=7, alerta_id=42))

    assert resultado.diagnostico.estado is EstadoDiagnostico.COMPLETO and resultado.borrador_id == "B-1"
    assert a.borradores.creados == [("B-1", 1, 42, 5, 1, "borrador")] and len(a.trazador.trazas) == 1
