# GENERADO por infra/scripts/generar-seguridad.py desde libs/seguridad_servicio/. No editar a mano.
"""Autenticación de las llamadas: token de dispositivo (SA-05) y token de servicio (D-07, ADR 0006)."""
import json
import logging
from dataclasses import dataclass

import jwt
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from fastapi import HTTPException, Request

from ...correlacion import campo_de_correlacion

registro = logging.getLogger("seguridad")
AUTENTICACION = {"WWW-Authenticate": "Bearer"}
MENSAJE_DE_SERVICIO = "Credenciales de servicio no válidas."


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
    """401 de un token de servicio. `registrar_denegacion` lee `evento` y `kid`; el `kid` lo manda el cliente y se recorta a 40 caracteres."""
    rechazo = HTTPException(401, MENSAJE_DE_SERVICIO, headers=AUTENTICACION)
    rechazo.evento, rechazo.kid = "token_de_servicio_rechazado", None if kid is None else str(kid)[:40]
    return rechazo


def registrar_denegacion(request: Request, exc: HTTPException) -> None:
    """Una línea JSON en el logger `seguridad` por cada 401 y 403 (A09:2025). Nunca el token, las cabeceras ni el cuerpo; los demás estados no se registran."""
    if exc.status_code not in (401, 403):
        return
    datos = {"evento": getattr(exc, "evento", "solicitud_denegada"), "estado": exc.status_code, "metodo": request.method,
             "ruta": request.url.path, "ip": request.client.host if request.client else None}
    datos.update(campo_de_correlacion())
    if hasattr(exc, "kid"):
        datos["kid"] = exc.kid
    registro.warning(json.dumps(datos, ensure_ascii=False))


def verificador_de_servicio(publicas: dict[str, Ed25519PublicKey]):
    """Valida un token de servicio (ADR 0006 v2): `kid` elige la clave pública, solo EdDSA, y `sub` debe ser igual a `kid`."""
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
            datos = jwt.decode(token, publica, algorithms=["EdDSA"], options={"require": ["exp", "sub", "scope", "pyme"]})
        except jwt.PyJWTError:
            raise _rechazo(kid)
        pyme = datos["pyme"]
        if datos["sub"] != kid or not isinstance(pyme, int) or isinstance(pyme, bool):
            raise _rechazo(kid)
        return CuentaDeServicio(kid, frozenset(str(datos["scope"]).split()), pyme)
    return verificar
