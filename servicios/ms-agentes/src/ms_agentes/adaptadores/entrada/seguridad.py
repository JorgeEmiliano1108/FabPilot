"""Autenticación de las llamadas: token de dispositivo (SA-05) y token de servicio (D-07, ADR 0006)."""
from dataclasses import dataclass

import jwt
from fastapi import HTTPException, Request


@dataclass(frozen=True)
class CuentaDeServicio:
    cuenta: str
    alcances: frozenset[str]
    pyme_id: int | None


def token_bearer(request: Request) -> str | None:
    cabecera = request.headers.get("authorization", "")
    esquema, _, token = cabecera.partition(" ")
    return token.strip() if esquema.lower() == "bearer" and token.strip() else None


def exigir_token(request: Request) -> str:
    token = token_bearer(request)
    if not token:
        raise HTTPException(401, "Falta el token del dispositivo.", headers={"WWW-Authenticate": "Bearer"})
    return token


def verificador_de_servicio(claves: dict[str, str]):
    """Devuelve la función que valida un token de servicio con la clave de la cuenta que dice ser."""
    def verificar(request: Request) -> CuentaDeServicio:
        token = token_bearer(request)
        no_valido = HTTPException(401, "Credenciales de servicio no válidas.", headers={"WWW-Authenticate": "Bearer"})
        if not token:
            raise no_valido
        try:
            cuenta = jwt.decode(token, options={"verify_signature": False}).get("sub")
            clave = claves.get(cuenta)
            if not clave:
                raise no_valido
            datos = jwt.decode(token, clave, algorithms=["HS256"], options={"require": ["exp", "sub"]})
        except (jwt.PyJWTError, AttributeError):
            raise no_valido
        pyme = datos.get("pyme")
        return CuentaDeServicio(cuenta, frozenset(str(datos.get("scope", "")).split()), int(pyme) if pyme is not None else None)
    return verificar
