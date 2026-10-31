"""Emite el token de servicio de SA-03 para llamar a C-06 y a C-03 (D-07, ADR 0006)."""
import time

import jwt


def emitir(cuenta: str, clave: str, scope: str, pyme_id: int, vigencia_s: int = 300) -> str:
    return jwt.encode({"sub": cuenta, "scope": scope, "pyme": pyme_id, "exp": int(time.time()) + vigencia_s}, clave, algorithm="HS256")
