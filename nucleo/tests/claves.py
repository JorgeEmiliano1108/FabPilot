"""Pares Ed25519 de prueba, generados en memoria en cada ejecución (ADR 0006 v2). Nunca se escribe un PEM en el repositorio."""
import time
import uuid

import jwt
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from rest_framework.test import APIClient

PARES = {c: Ed25519PrivateKey.generate() for c in ("SA-01", "SA-02", "SA-03", "SA-04")}


def publicas(*cuentas):
    return {c: PARES[c].public_key() for c in cuentas}


def token(cuenta, *, kid=None, clave=None, alg="EdDSA", sin=(), **claims):
    """Token de servicio de `cuenta`. Por defecto, bien formado; cada argumento permite estropear una parte."""
    ahora = int(time.time())
    datos = {"sub": cuenta, "scope": "alertas:crear", "pyme": 1, "iat": ahora, "exp": ahora + 300,
             "aud": "nucleo", "iss": "fabpilot", "jti": uuid.uuid4().hex, **claims}
    for c in sin:
        datos.pop(c)
    cabecera = {} if kid is False else {"kid": kid or cuenta}
    return jwt.encode(datos, PARES[cuenta] if clave is None else clave, algorithm=alg, headers=cabecera)


class ClienteDeServicio(APIClient):
    """Cliente de API interna que firma un token nuevo en cada petición, como los clientes reales de C-04 y C-05.

    El núcleo consume cada `jti` una sola vez (DT-97): reutilizar un token entre peticiones sería un reenvío y daría 401."""

    def __init__(self, cuenta, **claims):
        super().__init__()
        self._cuenta, self._claims = cuenta, claims

    def request(self, **kwargs):
        self.credentials(HTTP_AUTHORIZATION=f"Bearer {token(self._cuenta, **self._claims)}")
        return super().request(**kwargs)
