"""Adaptador de salida hacia C-11 (ADR 0050). SA-06 firma; la clave vive en un secreto Podman."""
from typing import Any
import json
import urllib.request

from nucleo_comun.clave_de_servicio import emitir_token_de_servicio
from nucleo_comun.entorno import leer
from nucleo_comun.tls_interno import contexto_tls_interno


def _token() -> str:
    return emitir_token_de_servicio("SA-06", "ingesta:extraer", 0, "ms-ingesta")


def extraer(url: str, marca: str, modelo: str) -> dict[str, Any]:
    base = leer("URL_INGESTA", "")
    if not base:
        raise RuntimeError("URL_INGESTA no configurada.")
    cuerpo = json.dumps({"url": url, "marca": marca, "modelo": modelo}).encode()
    peticion = urllib.request.Request(
        base.rstrip("/") + "/v1/extraer", data=cuerpo, method="POST",
        headers={"Authorization": f"Bearer {_token()}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(peticion, timeout=30.0, context=contexto_tls_interno()) as respuesta:
        resultado: dict[str, Any] = json.loads(respuesta.read())
        return resultado
