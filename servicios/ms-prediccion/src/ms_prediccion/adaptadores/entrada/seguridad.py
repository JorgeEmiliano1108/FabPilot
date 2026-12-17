# GENERADO por infra/scripts/generar-seguridad.py desde libs/seguridad_servicio/. No editar a mano.
"""Autenticación de las llamadas: token de dispositivo (SA-05) y token de servicio (D-07, ADR 0006)."""
import json
import logging
import re
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime, timezone
from http import HTTPStatus

import jwt
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse

from ...correlacion import campo_de_correlacion

registro = logging.getLogger("seguridad")
AUTENTICACION = {"WWW-Authenticate": "Bearer"}
MENSAJE_DE_SERVICIO = "Credenciales de servicio no válidas."
NOMBRE_POR_ESTADO = {401: "solicitud_denegada", 403: "solicitud_denegada", 429: "limite_de_ritmo"}
TIPO_DE_MEDIO = "application/problem+json"  # ADR 0016 (DT-22)


def problema(estado: int, detail: str, *, cabeceras: dict | None = None, **extensiones) -> JSONResponse:
    """Error RFC 9457 de todos los servicios: `type` about:blank, sin `instance`, extensiones opcionales."""
    cuerpo = {"type": "about:blank", "title": HTTPStatus(estado).phrase, "status": estado, "detail": detail,
              **{k: v for k, v in extensiones.items() if v}}
    return JSONResponse(cuerpo, status_code=estado, media_type=TIPO_DE_MEDIO, headers=cabeceras)


# Contrato OpenAPI del error, para `APIRouter(responses=...)`: mismo cuerpo en todos los servicios.
ESQUEMA_PROBLEMA = {"type": "object", "required": ["type", "title", "status", "detail"], "properties": {
    "type": {"type": "string"}, "title": {"type": "string"},
    "status": {"type": "integer"}, "detail": {"type": "string"}}}
RESPUESTAS_DE_ERROR = {estado: {"description": HTTPStatus(estado).phrase,
                               "content": {TIPO_DE_MEDIO: {"schema": ESQUEMA_PROBLEMA}}}
                       for estado in (401, 403, 422, 500)}


def sanear_identificador(valor, maximo: int = 40):
    """Dato de cliente que va al log: solo letras, dígitos, punto, guion, dos puntos y guion bajo (WP-01b/S4)."""
    if valor is None:
        return None
    return re.sub(r"[^A-Za-z0-9_.:-]", "_", str(valor))[:maximo]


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
    """Una línea JSON en el logger `seguridad` por cada 401, 403 y 429 (A09:2025, WP-01b/S4).

    Nunca el token, las cabeceras ni el cuerpo. El `kid` lo manda el cliente: se sanea aquí para que
    no pueda cerrar la línea ni falsificar otro evento, incluso aunque el emisor ya lo haya recortado.
    """
    if exc.status_code not in NOMBRE_POR_ESTADO:
        return
    datos = {"evento": getattr(exc, "evento", NOMBRE_POR_ESTADO[exc.status_code]),
             "estado": exc.status_code, "metodo": request.method,
             "ruta": request.url.path, "ip": request.client.host if request.client else None}
    datos.update(campo_de_correlacion())
    if hasattr(exc, "kid"):
        datos["kid"] = sanear_identificador(exc.kid)
    # DT-82: el mismo sobre que el núcleo (FormatoJson): ts, nivel y logger además del evento.
    datos = {"ts": datetime.now(timezone.utc).isoformat(), "nivel": "WARNING",
             "logger": registro.name, **datos}
    registro.warning(json.dumps(datos, ensure_ascii=False, sort_keys=True))


def verificador_de_servicio(publicas: dict[str, Ed25519PublicKey], audiencia: str = "fabpilot",
                            emisores: frozenset[str] = frozenset({"nucleo", "fabpilot"})):
    """Valida un token de servicio (ADR 0006 v2 + DT-62, DT-97): `kid` elige la pública, solo EdDSA,
    `sub` = `kid`, `aud` = servicio destino, `iss` conocido, `iat`/`jti` obligatorios y vida ≤ 300 s.

    Los emisores legítimos son C-03 (`iss="nucleo"`) y los servicios que emiten (`iss="fabpilot"`);
    un `iss` fuera de `emisores` se rechaza. Cada `jti` se consume una vez por proceso: es una
    defensa parcial (con varios workers o réplicas cada uno tiene su caché; mTLS sería la completa).
    """
    # jti ya visto → instante en que deja de recordarse. Acotada: no crece sin límite.
    vistos: OrderedDict[str, float] = OrderedDict()
    MAXIMO_JTI = 10_000
    candado = threading.Lock()

    def _consumir(jti: str, exp: int) -> bool:
        ahora = time.time()
        with candado:
            while vistos:
                clave, hasta = next(iter(vistos.items()))
                if hasta > ahora:
                    break
                vistos.popitem(last=False)
            if jti in vistos:
                return False
            if len(vistos) >= MAXIMO_JTI:
                vistos.popitem(last=False)
            vistos[jti] = min(float(exp), ahora + 300)
            return True

    def verificar(request: Request) -> CuentaDeServicio:
        token = token_bearer(request)
        if not token:
            raise HTTPException(401, MENSAJE_DE_SERVICIO, headers=AUTENTICACION)
        kid = None
        try:
            kid = jwt.get_unverified_header(token).get("kid")
            if not isinstance(kid, str):  # un kid no textual no es una clave: 401, no un 500 (DT-97)
                raise _rechazo(kid)
            publica = publicas.get(kid)
            if publica is None:
                raise _rechazo(kid)
            datos = jwt.decode(token, publica, algorithms=["EdDSA"], audience=audiencia,
                               options={"require": ["exp", "sub", "scope", "pyme", "aud", "iss", "iat", "jti"]})
        except jwt.PyJWTError:
            raise _rechazo(kid)
        pyme = datos["pyme"]
        if (datos["sub"] != kid or datos["iss"] not in emisores or not isinstance(pyme, int)
                or isinstance(pyme, bool) or not datos["jti"] or datos["exp"] - datos["iat"] > 300):
            raise _rechazo(kid)
        if not _consumir(datos["jti"], datos["exp"]):
            raise _rechazo(kid)
        return CuentaDeServicio(kid, frozenset(str(datos["scope"]).split()), pyme)
    return verificar
