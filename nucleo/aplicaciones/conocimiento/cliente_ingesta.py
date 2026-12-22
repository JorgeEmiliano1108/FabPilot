"""Adaptador de salida hacia C-11 (ADR 0050). SA-06 firma; la clave vive en un secreto Podman."""
from typing import Any

from nucleo_comun import cliente_interno
from nucleo_comun.entorno import leer


def extraer(url: str, marca: str, modelo: str) -> dict[str, Any]:
    base = leer("URL_INGESTA", "")
    if not base:
        raise RuntimeError("URL_INGESTA no configurada.")
    # La ingesta no pertenece a una PYME: el token lleva 0.
    resultado: dict[str, Any] = cliente_interno.pedir(
        base, "/v1/extraer", cuenta="SA-06", alcance="ingesta:extraer", pyme_id=0, audiencia="ms-ingesta",
        espera=30.0, cuerpo={"url": url, "marca": marca, "modelo": modelo})
    return resultado
