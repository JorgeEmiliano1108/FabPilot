"""E-02: trazadores de las ejecuciones (en logs estructurados o en LangSmith). El modelo real es `ModeloNim` (E-01, ADR 0028)."""
import json
import logging
import uuid
from typing import Any

registro = logging.getLogger("trazas")


class TrazadorEnLog:
    """Sin clave de LangSmith: la traza ya enmascarada va a los logs estructurados."""

    def registrar(self, traza: dict[str, Any]) -> None:
        registro.info(json.dumps(traza, ensure_ascii=False, default=str))


class TrazadorLangSmith:
    """E-02. Recibe la traza YA enmascarada por el dominio. [Sin verificar contra el servicio real: requiere clave, D-05.]"""

    def __init__(self, cliente: Any, proyecto: str = "mantenimiento-predictivo") -> None:
        self._cliente, self._proyecto = cliente, proyecto

    def registrar(self, traza: dict[str, Any]) -> None:
        self._cliente.create_run(
            name="diagnostico-alerta", run_type="chain", project_name=self._proyecto,
            id=uuid.UUID(traza["traza_id"]), inputs={k: traza[k] for k in ("pyme_id", "maquina_id", "alerta_id")},
            outputs={k: v for k, v in traza.items() if k not in ("pyme_id", "maquina_id", "alerta_id")},
        )
