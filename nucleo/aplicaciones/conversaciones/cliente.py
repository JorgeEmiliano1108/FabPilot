"""Adaptador de salida hacia C-04 (ADR 0052). SA-02 firma `conversacion:escribir`."""
from typing import Any

from nucleo_comun import cliente_interno
from nucleo_comun.entorno import leer


def responder(contexto: dict[str, Any], traza_id: str) -> dict[str, Any]:
    base = leer("URL_AGENTES", "")
    if not base:
        raise RuntimeError("URL_AGENTES no configurada.")
    # La PYME del token es la del cuerpo: C-04 exige que coincidan (DT-90).
    resultado: dict[str, Any] = cliente_interno.pedir(
        base, "/v1/conversaciones", cuenta="SA-02", alcance="conversacion:escribir", pyme_id=contexto["pyme_id"],
        audiencia="ms-agentes", espera=25.0,
        cuerpo={**contexto, "contexto_estable": contexto.get("contexto_estable")})
    return resultado
