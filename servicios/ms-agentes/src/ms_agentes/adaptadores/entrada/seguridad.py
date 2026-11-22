# GENERADO por infra/scripts/generar-seguridad.py desde libs/seguridad_servicio/. No editar a mano.
"""Autenticación de las llamadas: token de dispositivo (SA-05) y token de servicio (D-07, ADR 0006)."""
from dataclasses import dataclass

import jwt
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from fastapi import HTTPException, Request

from ..observabilidad import evento, sanear_identificador

AUTENTICACION = {"WWW-Authenticate": "Bearer"}
MENSAJE_DE_SERVICIO = "Credenciales de servicio no válidas."
NOMBRE_POR_ESTADO = {401: "solicitud_denegada", 403: "solicitud_denegada", 429: "limite_de_ritmo"}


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
        raise HTTPException(401, "Falta el token del dispositivo.", headers=AUTENTICACION)
    return token


def _rechazo(kid) -> HTTPException:
    """401 de un token de servicio. `registrar_denegacion` lee `evento` y `kid`; el `kid` se sanea y se recorta al registrar."""
    rechazo = HTTPException(401, MENSAJE_DE_SERVICIO, headers=AUTENTICACION)
    rechazo.evento, rechazo.kid = "token_de_servicio_rechazado", kid
    return rechazo


def registrar_denegacion(request: Request, exc: HTTPException) -> None:
    """Una línea del envelope en el logger `seguridad` por cada 401, 403 y 429 (A09:2025).

    Nunca el token, las cabeceras ni el cuerpo; los demás estados no se registran.
    """
    if exc.status_code not in (401, 403, 429):
        return
    datos = {"estado": exc.status_code, "metodo": request.method, "ruta": request.url.path,
             "ip": request.client.host if request.client else None}
    if hasattr(exc, "kid"):
        datos["kid"] = sanear_identificador(exc.kid)
    evento(getattr(exc, "evento", NOMBRE_POR_ESTADO[exc.status_code]), **datos)


def verificador_de_servicio(publicas: dict[str, Ed25519PublicKey], audiencia: str = "fabpilot"):
    """Valida un token de servicio (ADR 0006 v2 + DT-62): `kid` elige la pública, solo EdDSA, `sub` = `kid`,
    `aud`/`iss`/`iat`/`jti` obligatorios y vida ≤ 300 s (defense in depth frente a token robado o reutilizado)."""
    def verificar(request: Request) -> CuentaDeServicio:
        token = token_bearer(request)
        if not token:
            raise HTTPException(401, MENSAJE_DE_SERVICIO, headers=AUTENTICACION)
        kid = None
        try:
            kid = jwt.get_unverified_header(token).get("kid")
            publica = publicas.get(kid)
            if publica is None:
                raise _rechazo(kid)
            datos = jwt.decode(token, publica, algorithms=["EdDSA"], audience=audiencia,
                               options={"require": ["exp", "sub", "scope", "pyme", "aud", "iss", "iat", "jti"]})
        except jwt.PyJWTError:
            raise _rechazo(kid)
        pyme = datos["pyme"]
        if (datos["sub"] != kid or not isinstance(pyme, int) or isinstance(pyme, bool)
                or datos["iss"] != "fabpilot" or not datos["jti"]
                or datos["exp"] - datos["iat"] > 300):
            raise _rechazo(kid)
        return CuentaDeServicio(kid, frozenset(str(datos["scope"]).split()), pyme)
    return verificar
