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


def test_la_llamada_se_acota_al_presupuesto_restante():
    """DT-60: `timeout` y `max_tokens` de cada llamada no superan lo que queda de la ejecución."""
    vistos = []

    def transporte(req):
        vistos.append((json.loads(req.content)["max_tokens"], req.extensions["timeout"]["read"]))
        return respuesta({"causa_probable": "Desgaste en husillo", "ids_citados": ["L-20481"]})

    modelo = cliente_nim(transporte).acotado(segundos=4.0, tokens=120)
    modelo.diagnosticar(CONTEXTO)
    assert vistos == [(120, pytest.approx(4.0, abs=0.5))]
    # Con holgura, mandan los topes propios del cliente (15 s y 300 tokens).
    vistos.clear()
    cliente_nim(transporte).acotado(segundos=50.0, tokens=5000).diagnosticar(CONTEXTO)
    assert vistos == [(300, pytest.approx(15.0, abs=0.5))]


def test_el_presupuesto_se_reparte_entre_los_modelos_de_la_cadena():
    """Si el primer modelo consume el tiempo, el siguiente no recibe más que lo restante."""
    import time as _t
    tiempos = []

    def transporte(req):
        tiempos.append(req.extensions["timeout"]["read"])
        if len(tiempos) == 1:
            _t.sleep(0.6)
            return httpx.Response(503, json={"error": "lento"})
        return respuesta({"causa_probable": "Desgaste en husillo", "ids_citados": ["L-20481"]})

    cliente_nim(transporte).acotado(segundos=2.0, tokens=300).diagnosticar(CONTEXTO)
    assert tiempos[0] == pytest.approx(2.0, abs=0.3) and tiempos[1] < tiempos[0] - 0.4


def test_sin_presupuesto_no_se_llama_al_modelo():
    from ms_agentes.dominio.errores import LimiteExcedido
    llamadas = []
    modelo = cliente_nim(lambda r: llamadas.append(r) or respuesta({})).acotado(segundos=0.0, tokens=300)
    with pytest.raises(LimiteExcedido):
        modelo.diagnosticar(CONTEXTO)
    assert llamadas == []
