# GENERADO por infra/scripts/generar-seguridad.py desde libs/seguridad_servicio/. No editar a mano.
"""Emite el token de servicio de la cuenta indicada (D-07, ADR 0006 v2): EdDSA con `kid` = cuenta.

DT-62: `aud` es el servicio de destino, `iss` el emisor, `iat`/`jti` y vida corta. Un token robado
no sirve en otro servicio aunque coincida el alcance.
"""
import time
import uuid

import jwt
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def emitir(cuenta: str, privada: Ed25519PrivateKey, scope: str, pyme_id: int, vigencia_s: int = 300,
           audiencia: str = "fabpilot", emisor: str = "fabpilot", alcance: str = "") -> str:
    ahora = int(time.time())
    datos = {"sub": cuenta, "scope": scope, "pyme": pyme_id, "iat": ahora, "exp": ahora + vigencia_s,
             "aud": audiencia, "iss": emisor, "jti": uuid.uuid4().hex}
    if alcance:
        datos["alcance"] = alcance  # privilegio explícito (p. ej. «plataforma» en el outbox, DT-104)
    return jwt.encode(datos, privada, algorithm="EdDSA", headers={"kid": cuenta})
