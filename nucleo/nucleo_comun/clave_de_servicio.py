"""Clave y emisión de los tokens de servicio del núcleo (ADR 0006). Una sola fuente para los cinco clientes."""
import time
import uuid

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from .entorno import leer

VIDA_DEL_TOKEN_S = 300  # el verificador de los servicios rechaza más


def cargar_clave_ed25519(pem: str) -> Ed25519PrivateKey:
    clave = serialization.load_pem_private_key(pem.encode(), password=None)
    if not isinstance(clave, Ed25519PrivateKey):
        raise RuntimeError("La clave de servicio no es Ed25519.")  # el mensaje no incluye la clave
    return clave


def emitir_token_de_servicio(cuenta: str, alcance: str, pyme: int, audiencia: str) -> str:
    """Firma un token de vida corta de `cuenta` (p. ej. «SA-02») con su clave `JWT_SA_02_PRIVADA` (secreto de Podman)."""
    clave = cargar_clave_ed25519(leer(f"JWT_{cuenta.replace('-', '_')}_PRIVADA", obligatorio=True))
    ahora = int(time.time())
    return jwt.encode(
        {"sub": cuenta, "scope": alcance, "pyme": pyme, "iat": ahora, "exp": ahora + VIDA_DEL_TOKEN_S,
         "aud": audiencia, "iss": "nucleo", "jti": uuid.uuid4().hex},
        clave, algorithm="EdDSA", headers={"kid": cuenta},
    )
