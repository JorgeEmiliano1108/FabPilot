"""Autenticación de las llamadas: token de dispositivo (SA-05) y token de servicio (D-07, ADR 0006)."""
from dataclasses import dataclass

import jwt
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from fastapi import HTTPException, Request


@dataclass(frozen=True)
class CuentaDeServicio:
    cuenta: str
    alcances: frozenset[str]
    pyme_id: int


def token_bearer(request: Request) -> str | None:
    cabecera = request.headers.get("authorization", "")
    esquema, _, token = cabecera.partition(" ")
    return token.strip() if esquema.lower() == "bearer" and token.strip() else None


def exigir_token(request: Request) -> str:
    token = token_bearer(request)
    if not token:
        raise HTTPException(401, "Falta el token del dispositivo.", headers={"WWW-Authenticate": "Bearer"})
    return token


def verificador_de_servicio(publicas: dict[str, Ed25519PublicKey]):
    """Valida un token de servicio (ADR 0006 v2): `kid` elige la clave pública, solo EdDSA, y `sub` debe ser igual a `kid`."""
    def verificar(request: Request) -> CuentaDeServicio:
        token = token_bearer(request)
        no_valido = HTTPException(401, "Credenciales de servicio no válidas.", headers={"WWW-Authenticate": "Bearer"})
        if not token:
            raise no_valido
        try:
            kid = jwt.get_unverified_header(token).get("kid")
            publica = publicas.get(kid)
            if publica is None:
                raise no_valido
            datos = jwt.decode(token, publica, algorithms=["EdDSA"], options={"require": ["exp", "sub", "scope", "pyme"]})
        except jwt.PyJWTError:
            raise no_valido
        pyme = datos["pyme"]
        if datos["sub"] != kid or not isinstance(pyme, int) or isinstance(pyme, bool):
            raise no_valido
        return CuentaDeServicio(kid, frozenset(str(datos["scope"]).split()), pyme)
    return verificar
