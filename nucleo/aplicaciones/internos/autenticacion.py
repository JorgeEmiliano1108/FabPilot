"""Tokens de servicio (D-07, ADR 0006 v2): JWT EdDSA con `kid` = `sub` = cuenta (SA-xx), `scope`, `pyme` y vencimiento corto."""
import jwt
from django.conf import settings
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from aplicaciones.pymes.aislamiento import esta_aislada
from nucleo_comun.registro import marcar

from . import replay

MENSAJE = "Credenciales de servicio no válidas."


def _rechazo(kid: object) -> AuthenticationFailed:
    """401 con el evento `token_de_servicio_rechazado`. El `kid` lo manda el cliente: se recorta a 40 caracteres."""
    return marcar(AuthenticationFailed(MENSAJE), "token_de_servicio_rechazado", kid=None if kid is None else str(kid)[:40])


class CuentaDeServicio:
    is_authenticated = True
    is_active = True

    def __init__(self, cuenta: str, alcances: frozenset[str], pyme_id: int, plataforma: bool = False):
        self.cuenta, self.alcances, self.pyme_id = cuenta, alcances, pyme_id
        # Privilegio global explícito (DT-104): solo el claim `alcance=plataforma` lo concede,
        # nunca el simple hecho de que `pyme` valga 0.
        self.plataforma = plataforma


# Los emisores de tokens de servicio hacia el núcleo son los servicios FastAPI (C-04 y C-05),
# que firman con `iss="fabpilot"` (valor por defecto de `token_servicio.emitir`). C-03 no se
# llama a sí mismo con token de servicio. Un `iss` fuera de esta lista es 401 (DT-97).
EMISORES_ESPERADOS = frozenset({"fabpilot"})


class TokenDeServicio(BaseAuthentication):
    def authenticate_header(self, request: Request) -> str:
        return 'Bearer realm="servicio"'

    def authenticate(self, request: Request) -> tuple[CuentaDeServicio, None] | None:
        partes = get_authorization_header(request).split()
        if len(partes) != 2 or partes[0].lower() != b"bearer":
            return None
        cuenta: object = None
        try:
            cuenta = jwt.get_unverified_header(partes[1]).get("kid")
            if not isinstance(cuenta, str):  # un kid no textual no es una clave: 401, no un 500 (DT-97)
                raise _rechazo(cuenta)
            publica = settings.CLAVES_SERVICIO.get(cuenta)
            if publica is None:
                raise _rechazo(cuenta)
            datos = jwt.decode(partes[1], publica, algorithms=["EdDSA"], audience="nucleo",
                               options={"require": ["exp", "sub", "scope", "pyme", "aud", "iss", "iat", "jti"]})
        except jwt.PyJWTError:
            raise _rechazo(cuenta)
        if (datos["sub"] != cuenta or datos["iss"] not in EMISORES_ESPERADOS or not datos["jti"]
                or datos["exp"] - datos["iat"] > 300):
            raise _rechazo(cuenta)
        # ADR 0006 / D-07: el token de servicio lleva la PYME sobre la que actúa; sin ella no hay acceso.
        pyme = datos.get("pyme")
        if not isinstance(pyme, int) or isinstance(pyme, bool):
            raise _rechazo(cuenta)
        alcance = datos.get("alcance", "")
        if alcance not in ("", "plataforma") or (alcance == "plataforma" and pyme != 0):
            raise _rechazo(cuenta)
        if esta_aislada(pyme):  # DT-42: ningún servicio actúa sobre una PYME cortada
            raise marcar(AuthenticationFailed(MENSAJE), "pyme_aislada", kid=cuenta)
        # DT-97: el `jti` se consume al final, cuando todo lo demás es válido; un token rechazado no gasta su `jti`.
        if not replay.consumir(datos["jti"], datos["exp"]):
            raise _rechazo(cuenta)
        return CuentaDeServicio(cuenta, frozenset(str(datos.get("scope", "")).split()), pyme,
                                plataforma=alcance == "plataforma"), None


class PermisoDeServicio(BasePermission):
    """La vista declara `cuentas_permitidas` y `alcance`. Lo demás se deniega."""

    def has_permission(self, request: Request, view: APIView) -> bool:
        u = request.user
        return (
            isinstance(u, CuentaDeServicio)
            and u.cuenta in getattr(view, "cuentas_permitidas", ())
            and getattr(view, "alcance", None) in u.alcances
        )
