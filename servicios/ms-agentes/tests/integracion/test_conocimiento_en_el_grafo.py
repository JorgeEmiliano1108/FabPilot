"""F2.2 · AG-05 recupera un Manual aprobado y el modelo solo cita lo recuperado (LLM01/LLM09)."""
from ms_agentes.adaptadores.salida import memoria
from ms_agentes.adaptadores.salida.grafo_langgraph import EjecutorLangGraph
from ms_agentes.dominio.casos_de_uso import EjecutarDiagnostico
from ms_agentes.dominio.controlador import ControlDeEjecucion
from ms_agentes.dominio.herramientas import HerramientasDeAlerta
from ms_agentes.dominio.modelos import (ContextoDeAlerta, EstadoDiagnostico, FragmentoDeConocimiento,
                                        MetadatosDeMaquina, PropuestaDeDiagnostico, PropuestaDeRepuesto)

from tests.integracion.test_grafo import AHORA, Modelo, Mundo, Trazador

CTX = ContextoDeAlerta(pyme_id=1, maquina_id=7, alerta_id=42,
                       metadatos=MetadatosDeMaquina(marca="Haas", modelo="VF-2"))
FRAGMENTO = FragmentoDeConocimiento(fragmento_id=5, documento_id=11, pagina=14, texto="Cambiar aceite cada 500 h",
                                    fuente="Manual Haas", url="https://ejemplo.mx/m.pdf", fecha_verificacion="2026-11-02")


class Conocimiento:
    def buscar(self, *, pyme_id, marca, modelo, consulta):
        assert (pyme_id, marca, modelo) == (1, "Haas", "VF-2")
        return [FRAGMENTO]


def armar(modelo):
    mundo, tr = Mundo(), Trazador()
    caso = EjecutarDiagnostico(
        EjecutorLangGraph(modelo, lambda _: frozenset()), tr,
        lambda ctx: HerramientasDeAlerta(ctx, mundo, mundo, mundo, mundo, mundo, ahora=lambda: AHORA,
                                         conocimiento=Conocimiento()),
        registro=memoria.RegistroDeDiagnosticosMemoria(), fabrica_de_control=ControlDeEjecucion,
        nombres_a_enmascarar=lambda _: frozenset(),
    )
    return caso


def test_el_manual_recuperado_se_cita_con_documento_y_pagina():
    modelo = Modelo(ids=("L-20481", "M-11#p14"))

    resultado = armar(modelo)(CTX)

    assert resultado.diagnostico.estado is EstadoDiagnostico.COMPLETO
    assert "M-11#p14" in resultado.diagnostico.evidencia
    cita = next(c for c in resultado.diagnostico.evidencia_detalle if c.referencia == "M-11#p14")
    assert cita.tipo == "manual" and cita.resumen == "Cambiar aceite cada 500 h"
    assert cita.fecha == "2026-11-02" and cita.fuente == "Manual Haas" and cita.pagina == 14
    assert modelo.contextos[0]["conocimiento"][0]["referencia"] == "M-11#p14"


def test_una_cita_de_manual_no_recuperado_es_inventada():
    resultado = armar(Modelo(ids=("L-20481", "M-99#p1")))(CTX)

    assert resultado.diagnostico.estado is EstadoDiagnostico.INCOMPLETO
    assert resultado.borrador_id is None
