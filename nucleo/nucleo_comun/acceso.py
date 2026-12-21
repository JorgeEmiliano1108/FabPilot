"""Línea de acceso de gunicorn en JSON (DT-82, A09:2025): el mismo sobre que el registro de seguridad y el ID de la solicitud.

Se activa con `--logger-class nucleo_comun.acceso.RegistroDeAcceso`. El ID se lee de la cabecera `X-Request-ID` de la respuesta, que ya puso
`CorrelacionMiddleware`: gunicorn escribe el acceso cuando la petición terminó y el contexto de correlación ya no existe.
Solo se escribe la ruta: la consulta puede llevar datos del cliente y nunca sale.
"""
import json
from datetime import datetime, timezone
from typing import Any

from gunicorn.glogging import Logger  # type: ignore[import-untyped]


class RegistroDeAcceso(Logger):  # type: ignore[misc]
    def access(self, resp: Any, req: Any, environ: dict[str, Any], request_time: Any) -> None:
        if not self.access_log_enabled:
            return
        datos: dict[str, Any] = {
            "ts": datetime.now(timezone.utc).isoformat(), "nivel": "INFO", "logger": "acceso", "evento": "acceso",
            "estado": int(str(resp.status).split()[0]), "metodo": environ.get("REQUEST_METHOD"),
            "ruta": environ.get("PATH_INFO"), "ip": environ.get("REMOTE_ADDR"),
            "duracion_ms": round(request_time.total_seconds() * 1000, 1),
        }
        solicitud = next((v for k, v in resp.headers if k.lower() == "x-request-id"), None)
        if solicitud:
            datos["solicitud"] = solicitud
        self.access_log.info(json.dumps(datos, ensure_ascii=False, sort_keys=True))
