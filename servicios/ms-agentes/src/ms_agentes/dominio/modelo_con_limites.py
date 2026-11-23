"""DT-60: control de presupuesto ANTES de la llamada al modelo (LLM10, RNF-07).

Decora el puerto `ModeloDeLenguaje` sin cambiar su interfaz: si no quedan tokens, falla cerrado y el modelo
nunca se invoca. Publica además el presupuesto restante para que el adaptador fije `timeout` y `max_tokens`.
"""
from .errores import LimiteExcedido
from .presupuesto import publicar


class ModeloConLimites:
    def __init__(self, modelo, control):
        self._modelo, self._control = modelo, control

    @property
    def tokens_ultima_llamada(self) -> int:
        return self._modelo.tokens_ultima_llamada

    def _publicar_presupuesto(self):
        presupuesto = self._control.presupuesto_restante()
        if presupuesto.tokens <= 0:
            raise LimiteExcedido("no quedan tokens para la llamada al modelo")
        return publicar(presupuesto)

    def diagnosticar(self, contexto):
        with self._publicar_presupuesto():
            return self._modelo.diagnosticar(contexto)

    def elegir_repuesto(self, contexto, candidatos):
        with self._publicar_presupuesto():
            return self._modelo.elegir_repuesto(contexto, candidatos)
