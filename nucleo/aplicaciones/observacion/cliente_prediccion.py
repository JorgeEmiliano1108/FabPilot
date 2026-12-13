"""Adaptador de salida hacia C-05 (ADR 0006 v2, ADR 0055).

La frescura se mide por el último Puntaje de riesgo calculado, no por `/salud` (ND-04): un
servicio que responde pero no evalúa es silencio con apariencia de salud. SA-02 firma con el
único alcance que necesita, `riesgo:leer`, y la PYME en el token.

Devuelve `None` cuando no hay Puntaje o no se pudo consultar: ambos casos exigen atención
distinta, pero ninguno puede tratarse como «al día».
"""
import json
import logging
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime

import jwt
from cryptography.hazmat.primitives import serialization

from nucleo_comun.entorno import leer
from nucleo_comun.tls_interno import contexto_tls_interno

registro = logging.getLogger(__name__)

VIDA_DEL_TOKEN = 300
TIEMPO_DE_ESPERA = 3.0


def _token(pyme_id: int) -> str:
    pem = leer("JWT_SA_02_PRIVADA", obligatorio=True)
    clave = serialization.load_pem_private_key(pem.encode(), password=None)
    ahora = int(time.time())
    return jwt.encode(
        {"sub": "SA-02", "scope": "riesgo:leer", "pyme": pyme_id, "iat": ahora,
         "exp": ahora + VIDA_DEL_TOKEN, "aud": "ms-prediccion", "iss": "nucleo", "jti": uuid.uuid4().hex},
        clave, algorithm="EdDSA", headers={"kid": "SA-02"},
    )


def ultimo_puntaje(pyme_id: int, maquina_id: int) -> datetime | None:
    """`calculado_en` del último Puntaje de riesgo, o None si no hay o no se pudo consultar."""
    base = leer("URL_PREDICCION", "")
    if not base:
        return None
    consulta = urllib.parse.urlencode({"pyme_id": pyme_id, "maquina_id": maquina_id})
    peticion = urllib.request.Request(
        base.rstrip("/") + f"/v1/riesgo?{consulta}",
        headers={"Authorization": f"Bearer {_token(pyme_id)}"},
    )
    try:
        with urllib.request.urlopen(peticion, timeout=TIEMPO_DE_ESPERA, context=contexto_tls_interno()) as respuesta:
            return datetime.fromisoformat(json.loads(respuesta.read())["calculado_en"])
    except urllib.error.HTTPError as error:
        if error.code != 404:  # 404 es «aún no hay puntaje», no un fallo de consulta
            registro.warning("C-05 respondió %s al consultar el último Puntaje.", error.code)
        return None
    except Exception:
        registro.warning("No se pudo consultar el último Puntaje en C-05.")
        return None
