"""E-01 y E-02. Mientras D-05 siga abierta no hay proveedor real: por defecto el modelo NO está configurado y las ejecuciones
terminan «incompletas». Nunca se inventa un diagnóstico (RF-07)."""
import json
import logging
import uuid

from ...dominio.modelos import PropuestaDeDiagnostico, PropuestaDeRepuesto, Repuesto

registro = logging.getLogger("trazas")


class ModeloNoConfigurado:
    tokens_ultima_llamada = 0

    def diagnosticar(self, contexto: dict) -> PropuestaDeDiagnostico:
        raise RuntimeError("No hay proveedor LLM configurado (D-05 abierta).")

    def elegir_repuesto(self, contexto: dict, candidatos: list[Repuesto]) -> PropuestaDeRepuesto | None:
        raise RuntimeError("No hay proveedor LLM configurado (D-05 abierta).")


class TrazadorEnLog:
    """Sin clave de LangSmith: la traza ya enmascarada va a los logs estructurados."""

    def registrar(self, traza: dict) -> None:
        registro.info(json.dumps(traza, ensure_ascii=False, default=str))


class TrazadorLangSmith:
    """E-02. Recibe la traza YA enmascarada por el dominio. [Sin verificar contra el servicio real: requiere clave, D-05.]"""

    def __init__(self, cliente, proyecto: str = "mantenimiento-predictivo"):
        self._cliente, self._proyecto = cliente, proyecto

    def registrar(self, traza: dict) -> None:
        self._cliente.create_run(
            name="diagnostico-alerta", run_type="chain", project_name=self._proyecto,
            id=uuid.UUID(traza["traza_id"]), inputs={k: traza[k] for k in ("pyme_id", "maquina_id", "alerta_id")},
            outputs={k: v for k, v in traza.items() if k not in ("pyme_id", "maquina_id", "alerta_id")},
        )
