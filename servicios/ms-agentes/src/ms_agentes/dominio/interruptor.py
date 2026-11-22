"""DT-44: interruptor de emergencia de C-04 (LLM01/LLM06). Implementa el puerto `EjecutorDeGrafo`
y nunca llama al modelo cuando está activo: falla cerrado con un error de dominio legible."""
from .errores import AgentesDesactivados


class EjecutorDesactivado:
    def ejecutar(self, contexto, herramientas, control, traza_id):
        raise AgentesDesactivados("agentes desactivados por el interruptor de emergencia")
