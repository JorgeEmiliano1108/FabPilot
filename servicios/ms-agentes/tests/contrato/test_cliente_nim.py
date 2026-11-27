"""E-01 (ADR 0028): cliente NVIDIA NIM real con cadena de fallback, salida validada,
allowlist y enmascarado ANTES de la llamada. Sin tráfico de red: httpx.MockTransport.
"""
import json
from datetime import datetime, timezone

import httpx
import pytest
from openai import OpenAI

from ms_agentes.adaptadores.salida.allowlist import url_permitida
from ms_agentes.adaptadores.salida.grafo_langgraph import datos_para_el_modelo
from ms_agentes.adaptadores.salida.modelo_nim import BASE_URL, CADENA_DE_MODELOS, ModeloNim
from ms_agentes.dominio.modelos import LecturaResumen, ParoResumen, Repuesto, Riesgo

CONTEXTO = {"lecturas": [{"id": "L-20481", "valores": {"vibracion_mm_s": 7.8}}],
            "paros": [{"id": "P-318", "causa": "Ruido en husillo"}],
            "riesgo": {"valor": 0.82, "umbral": 0.70}}


def cliente_nim(transporte, modelos=CADENA_DE_MODELOS):
    http = httpx.Client(transport=httpx.MockTransport(transporte))
    cliente = OpenAI(api_key="prueba", base_url="http://nim", http_client=http, max_retries=0)
    return ModeloNim(api_key="prueba", base_url="http://nim", modelos=modelos, cliente=cliente, exigir_allowlist=False)


def respuesta(contenido: dict, total_tokens: int = 123) -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(contenido)}}],
                                     "usage": {"total_tokens": total_tokens}})


def test_cliente_nim_responde():
    vistos = []

    def transporte(req):
        vistos.append(json.loads(req.content))
        return respuesta({"causa_probable": "Desgaste en husillo", "ids_citados": ["L-20481", "P-318"]})

    modelo = cliente_nim(transporte)
    propuesta = modelo.diagnosticar(CONTEXTO)

    assert propuesta.causa_probable == "Desgaste en husillo"
    assert set(propuesta.ids_citados) == {"L-20481", "P-318"}
    assert modelo.tokens_ultima_llamada == 123
    assert modelo.modelo_activo == CADENA_DE_MODELOS[0]
    assert vistos[0]["model"] == CADENA_DE_MODELOS[0]


def test_fallback_nim():
    intentos = []

    def transporte(req):
        cuerpo = json.loads(req.content)
        intentos.append(cuerpo["model"])
        if len(intentos) == 1:
            return httpx.Response(429, json={"error": "tier gratuito agotado"})
        return respuesta({"causa_probable": "Falla térmica", "ids_citados": ["L-20481"]})

    modelo = cliente_nim(transporte)
    propuesta = modelo.diagnosticar(CONTEXTO)

    assert intentos == [CADENA_DE_MODELOS[0], CADENA_DE_MODELOS[1]]
    assert modelo.modelo_activo == CADENA_DE_MODELOS[1]
    assert propuesta.ids_citados == ["L-20481"]


def test_se_agota_la_cadena_y_el_grafo_termina_incompleto():
    def transporte(_req):
        return httpx.Response(503, json={"error": "no disponible"})

    modelo = cliente_nim(transporte)
    with pytest.raises(RuntimeError, match="cadena de modelos NIM"):
        modelo.diagnosticar(CONTEXTO)


def test_salida_invalida_no_llega_al_grafo():
    def transporte(_req):
        return respuesta({"causa_probable": "", "ids_citados": []})

    with pytest.raises(Exception):
        cliente_nim(transporte).diagnosticar(CONTEXTO)


def test_datos_enmascarados_antes_de_nim():
    ahora = datetime(2026, 11, 23, tzinfo=timezone.utc)
    estado = {
        "lecturas": [LecturaResumen(id="L-1", marca_de_tiempo=ahora, valores={"vibracion_mm_s": 7.8})],
        "paros": [ParoResumen(id="P-1", inicio=ahora, fin=ahora, tipo="no_planificado",
                              causa="Lo revisó Juan Pérez juan.perez@planta.mx al 555 123 4567")],
        "riesgo": Riesgo(valor=0.82, umbral=0.70),
    }
    payload = json.dumps(datos_para_el_modelo(estado, frozenset({"Juan Pérez"})), ensure_ascii=False)

    assert "juan.perez@planta.mx" not in payload
    assert "Juan Pérez" not in payload
    assert "555 123 4567" not in payload
    assert "L-1" in payload and "P-1" in payload


def test_allowlist_nim_solo_integrate_nvidia():
    assert url_permitida(BASE_URL) is True
    assert url_permitida("https://integrate.api.nvidia.com/v1/chat/completions") is True
    assert url_permitida("http://integrate.api.nvidia.com/v1") is False
    assert url_permitida("https://otro.ejemplo.mx/v1") is False
    assert url_permitida("https://integrate.api.nvidia.com.evil.mx/v1") is False


def test_sin_api_key_no_arranca():
    with pytest.raises(RuntimeError, match="NIM_API_KEY"):
        ModeloNim(api_key="")


def test_repuesto_fuera_de_los_candidatos_no_se_devuelve():
    def transporte(_req):
        return respuesta({"repuesto_id": 999, "cantidad": 1})

    modelo = cliente_nim(transporte)
    with pytest.raises(ValueError, match="fuera del catálogo"):
        modelo.elegir_repuesto(CONTEXTO, [Repuesto(id=5, nombre="Rodamiento", precio=100.0)])
