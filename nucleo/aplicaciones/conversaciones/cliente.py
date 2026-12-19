"""Adaptador de salida hacia C-04 (ADR 0052). SA-02 firma `conversacion:escribir`."""
from typing import Any
import json
import time
import urllib.request
import uuid

import jwt
from nucleo_comun.clave_de_servicio import cargar_clave_ed25519
from nucleo_comun.entorno import leer
from nucleo_comun.tls_interno import contexto_tls_interno


def _token(pyme_id: int) -> str:
    """SA-02 con la PYME de la conversación: C-04 exige que el token y el cuerpo coincidan (DT-90)."""
    pem = leer("JWT_SA_02_PRIVADA", obligatorio=True)
    clave = cargar_clave_ed25519(pem)
    ahora = int(time.time())
    return jwt.encode(
        {"sub": "SA-02", "scope": "conversacion:escribir", "pyme": pyme_id, "iat": ahora, "exp": ahora + 300,
         "aud": "ms-agentes", "iss": "nucleo", "jti": uuid.uuid4().hex},
        clave, algorithm="EdDSA", headers={"kid": "SA-02"},
    )


def responder(contexto: dict[str, Any], traza_id: str) -> dict[str, Any]:
    base = leer("URL_AGENTES", "")
    if not base:
        raise RuntimeError("URL_AGENTES no configurada.")
    cuerpo = json.dumps({**contexto, "pyme_id": contexto["pyme_id"],
                         "contexto_estable": contexto.get("contexto_estable")}).encode()
    peticion = urllib.request.Request(
        base.rstrip("/") + "/v1/conversaciones", data=cuerpo, method="POST",
        headers={"Authorization": f"Bearer {_token(contexto['pyme_id'])}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(peticion, timeout=25.0, context=contexto_tls_interno()) as respuesta:
        resultado: dict[str, Any] = json.loads(respuesta.read())
        return resultado
