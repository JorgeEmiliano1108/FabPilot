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


def test_no_llama_al_modelo_si_no_quedan_tokens():
    control = ControlDeEjecucion(max_tokens=5)
    control.registrar_tokens(5)                       # presupuesto agotado ANTES de la llamada
    modelo = ModeloCualquiera()
    envuelto = ModeloConLimites(modelo, control)
    with pytest.raises(LimiteExcedido):
        envuelto.diagnosticar({})
    assert modelo.llamadas == 0                        # falla cerrado, sin invocar al modelo
