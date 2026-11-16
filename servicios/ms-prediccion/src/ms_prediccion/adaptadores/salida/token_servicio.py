# GENERADO por infra/scripts/generar-seguridad.py desde libs/seguridad_servicio/. No editar a mano.
"""Emite el token de servicio de la cuenta indicada (D-07, ADR 0006 v2): EdDSA con `kid` = cuenta."""
import time

import jwt
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def emitir(cuenta: str, privada: Ed25519PrivateKey, scope: str, pyme_id: int, vigencia_s: int = 300) -> str:
    datos = {"sub": cuenta, "scope": scope, "pyme": pyme_id, "exp": int(time.time()) + vigencia_s}
    return jwt.encode(datos, privada, algorithm="EdDSA", headers={"kid": cuenta})
