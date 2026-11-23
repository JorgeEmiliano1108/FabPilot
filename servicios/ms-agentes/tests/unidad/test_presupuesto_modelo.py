"""DT-60 / LLM10: el presupuesto de tokens se comprueba ANTES de la llamada al modelo, no después."""
import pytest

from ms_agentes.dominio.controlador import ControlDeEjecucion
from ms_agentes.dominio.errores import LimiteExcedido
from ms_agentes.dominio.modelo_con_limites import ModeloConLimites


class ModeloCualquiera:
    """Doble unitario: verifica el puerto ModeloDeLenguaje (contrato en tests/contrato/)."""
    tokens_ultima_llamada = 10

    def __init__(self):
        self.llamadas = 0

    def diagnosticar(self, contexto):
        self.llamadas += 1
        return object()

    def elegir_repuesto(self, contexto, candidatos):
        self.llamadas += 1
        return None


def test_el_adaptador_recibe_tokens_y_segundos_restantes():
    """DT-60: el presupuesto se publica sin cambiar la firma del puerto y llega a la llamada HTTP."""
    import json

    import httpx

    from ms_agentes.adaptadores.salida.modelo_qwen3 import ModeloQwen3
    from ms_agentes.dominio.peticion_al_modelo import construir_peticion

    vistos = []

    def servidor(req):
        contenido = json.dumps({"causa_probable": "Desgaste", "ids_citados": ["L-1"], "sin_evidencia_suficiente": False})
        return httpx.Response(200, json={"choices": [{"message": {"content": contenido}}], "usage": {"completion_tokens": 7}})

    real = httpx.Client(base_url="http://ms-modelo:8080", transport=httpx.MockTransport(servidor))

    class ClienteEspia:
        """Doble unitario: verifica el contrato HTTP del adaptador ModeloQwen3 (/v1/chat/completions)."""
        def post(self, url, **kwargs):
            vistos.append(kwargs)
            return real.post(url, json=kwargs["json"])

    control = ControlDeEjecucion(max_tokens=100, max_segundos=30, reloj=lambda: 0.0)
    modelo = ModeloConLimites(ModeloQwen3("http://ms-modelo:8080", cliente=ClienteEspia()), control)
    contexto = construir_peticion({"lecturas": [{"id": "L-1", "valores": {}}]}).model_dump()
    modelo.diagnosticar(contexto)

    assert vistos[0]["json"]["max_tokens"] == 100
    assert 0 < vistos[0]["timeout"] <= 30


def test_no_llama_al_modelo_si_no_quedan_tokens():
    control = ControlDeEjecucion(max_tokens=5)
    control.registrar_tokens(5)                       # presupuesto agotado ANTES de la llamada
    modelo = ModeloCualquiera()
    envuelto = ModeloConLimites(modelo, control)
    with pytest.raises(LimiteExcedido):
        envuelto.diagnosticar({})
    assert modelo.llamadas == 0                        # falla cerrado, sin invocar al modelo
