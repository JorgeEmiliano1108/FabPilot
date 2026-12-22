"""Autenticación del admin de Django con el bloqueo por intentos del acceso por API (DT-57, A07:2025, ADR 0008 y 0010).

Solo bloquea cuando la petición viene de `/api/admin/`: el acceso por API ya cuenta sus propios fallos y no deben sumarse dos veces.
Mientras la cuenta está bloqueada no se evalúa la contraseña, ni siquiera la correcta (el bloqueo no es un oráculo)."""
from django.contrib.auth.backends import ModelBackend

from nucleo_comun.registro import ip_de

from . import bloqueo
from .habilitada import cuenta_habilitada

RUTA_DEL_ADMIN = "/api/admin/"


class RespaldoConBloqueo(ModelBackend):
    """Único backend de la app: igual que `ModelBackend` salvo en el admin, donde aplica el bloqueo.

    No se deja `ModelBackend` como segundo backend: aceptaría la contraseña correcta de una cuenta bloqueada."""

    def user_can_authenticate(self, user):
        return cuenta_habilitada(user)

    def authenticate(self, request, username=None, password=None, **kwargs):
        if request is None or not request.path.startswith(RUTA_DEL_ADMIN) or not username:
            return super().authenticate(request, username=username, password=password, **kwargs)
        if bloqueo.segundos_de_bloqueo(username, ip_de(request)):
            return None
        usuario = super().authenticate(request, username=username, password=password, **kwargs)
        if usuario is None:
            bloqueo.registrar_fallo(username, ip_de(request))
            return None
        bloqueo.registrar_exito(username, ip_de(request))
        return usuario
