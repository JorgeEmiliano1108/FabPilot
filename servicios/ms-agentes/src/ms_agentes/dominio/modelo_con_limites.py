"""DT-60: control de presupuesto ANTES de la llamada al modelo (LLM10, RNF-07).

Decora el puerto `ModeloDeLenguaje` sin cambiar su interfaz: si no quedan tokens, falla cerrado y el modelo
nunca se invoca. El proveedor real (D-05) recibirá además `timeout` y `max_tokens` del presupuesto restante.
"""
from .errores import LimiteExcedido


class ModeloConLimites:
    def __init__(self, modelo, control):
        self._modelo, self._control = modelo, control

    @property
    def tokens_ultima_llamada(self) -> int:
        return self._modelo.tokens_ultima_llamada

    def _comprobar(self):
        if self._control.presupuesto_restante() <= 0:
            raise LimiteExcedido("no quedan tokens para la llamada al modelo")

    def diagnosticar(self, contexto):
        self._comprobar()
        return self._modelo.diagnosticar(contexto)

    def elegir_repuesto(self, contexto, candidatos):
        self._comprobar()
        return self._modelo.elegir_repuesto(contexto, candidatos)
