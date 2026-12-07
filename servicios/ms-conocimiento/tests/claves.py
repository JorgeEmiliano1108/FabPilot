# GENERADO por infra/scripts/generar-seguridad.py desde libs/seguridad_servicio/. No editar a mano.
"""Pares Ed25519 de prueba, generados en memoria en cada ejecución (ADR 0006 v2). Nunca se escribe un PEM en el repositorio."""
import time
import uuid

import jwt
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

PARES = {c: Ed25519PrivateKey.generate() for c in ("SA-01", "SA-02", "SA-03", "SA-04", "SA-06")}

# El generador sustituye esta audiencia por el nombre del servicio (DT-62).
AUDIENCIA = "ms-conocimiento"


def publicas(*cuentas):
    return {c: PARES[c].public_key() for c in cuentas}


def token(cuenta, *, kid=None, clave=None, alg="EdDSA", sin=(), **claims):
    """Token de servicio de `cuenta`. Por defecto, bien formado; cada argumento permite estropear una parte."""
    ahora = int(time.time())
    datos = {"sub": cuenta, "scope": "lecturas:leer", "pyme": 1, "iat": ahora, "exp": ahora + 300,
             "aud": AUDIENCIA, "iss": "fabpilot", "jti": uuid.uuid4().hex, **claims}
    for c in sin:
        datos.pop(c)
    cabecera = {} if kid is False else {"kid": kid or cuenta}
    return jwt.encode(datos, PARES[cuenta] if clave is None else clave, algorithm=alg, headers=cabecera)
