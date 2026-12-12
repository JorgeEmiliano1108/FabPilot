"""Adaptador de salida hacia C-06 (ADR 0006 v2, ADR 0062, DT-86).

C-03 pide la última Lectura por Máquina para decidir el Modo (Básico/Predictivo) y mostrar su
antigüedad. Firma como SA-01 con el único alcance que necesita, `lecturas:leer`, y la PYME en el
token: C-06 no deja leer otra. La clave privada vive en un secreto Podman.

Si C-06 no responde, devuelve un mapa vacío: el panel no se cae por un servicio ausente y `modo_de`
conserva su respaldo histórico (la Alerta). Un fallo de red no se confunde con «no hay lecturas».
"""
import json
import logging
import time
import urllib.parse
import urllib.request
import uuid
from datetime import datetime

import jwt
from cryptography.hazmat.primitives import serialization

from nucleo_comun.entorno import leer
from nucleo_comun.tls_interno import contexto_tls_interno

registro = logging.getLogger(__name__)

VIDA_DEL_TOKEN = 300  # segundos; el verificador de los servicios rechaza más
TIEMPO_DE_ESPERA = 3.0  # segundos; el panel no espera más por C-06


def _token(pyme_id: int) -> str:
    pem = leer("JWT_SA_01_PRIVADA", obligatorio=True)
    clave = serialization.load_pem_private_key(pem.encode(), password=None)
    ahora = int(time.time())
    return jwt.encode(
        {"sub": "SA-01", "scope": "lecturas:leer", "pyme": pyme_id, "iat": ahora,
         "exp": ahora + VIDA_DEL_TOKEN, "aud": "ms-telemetria", "iss": "nucleo", "jti": uuid.uuid4().hex},
        clave, algorithm="EdDSA", headers={"kid": "SA-01"},
    )


def ultimas(pyme_id: int) -> dict[int, datetime]:
    """Última marca de tiempo por `maquina_id`. Una sola llamada por panel, no una por Máquina."""
    base = leer("URL_TELEMETRIA", "")
    if not base:
        return {}
    consulta = urllib.parse.urlencode({"pyme_id": pyme_id})
    peticion = urllib.request.Request(
        base.rstrip("/") + f"/v1/lecturas/ultimas?{consulta}",
        headers={"Authorization": f"Bearer {_token(pyme_id)}"},
    )
    try:
        with urllib.request.urlopen(peticion, timeout=TIEMPO_DE_ESPERA, context=contexto_tls_interno()) as respuesta:
            datos = json.loads(respuesta.read())
    except Exception:
        # Sin URL válida, sin red o con un 4xx/5xx: se registra y se sigue sin lecturas.
        registro.warning("No se pudo consultar la última Lectura en C-06; el Modo usa su respaldo.")
        return {}
    return {int(fila["maquina_id"]): datetime.fromisoformat(fila["marca_de_tiempo"]) for fila in datos}
