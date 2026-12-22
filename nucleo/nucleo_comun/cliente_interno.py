"""Petición firmada de C-03 a un servicio interno (ADR 0006 v2): token de servicio, TLS interno y JSON.

No decide qué hacer ante un fallo: deja salir la excepción y cada adaptador aplica su política.
"""
import json
import urllib.request
from typing import Any

from nucleo_comun.clave_de_servicio import emitir_token_de_servicio
from nucleo_comun.tls_interno import contexto_tls_interno


def pedir(base: str, ruta: str, *, cuenta: str, alcance: str, pyme_id: int, audiencia: str, espera: float,
          cuerpo: dict[str, Any] | None = None) -> Any:
    """GET, o POST si hay `cuerpo`. Devuelve el JSON de la respuesta, o None si vino vacía."""
    cabeceras = {"Authorization": f"Bearer {emitir_token_de_servicio(cuenta, alcance, pyme_id, audiencia)}"}
    datos = None
    if cuerpo is not None:
        datos = json.dumps(cuerpo).encode()
        cabeceras["Content-Type"] = "application/json"
    peticion = urllib.request.Request(base.rstrip("/") + ruta, data=datos, headers=cabeceras)
    with urllib.request.urlopen(peticion, timeout=espera, context=contexto_tls_interno()) as respuesta:
        contenido = respuesta.read()
    return json.loads(contenido) if contenido else None
