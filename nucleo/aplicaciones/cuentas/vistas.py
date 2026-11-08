"""Acceso y refresco de tokens con bloqueo por intentos (RF-01, DT-04) y límite de ritmo por IP (API4:2023)."""
from rest_framework.exceptions import AuthenticationFailed, Throttled
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from . import bloqueo

MENSAJE_DE_BLOQUEO = "Demasiados intentos fallidos. Inténtalo de nuevo más tarde."


class AccesoConBloqueo(TokenObtainPairView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "acceso"

    def post(self, request, *args, **kwargs):
        correo = request.data.get("email") if hasattr(request.data, "get") else None
        espera = bloqueo.segundos_de_bloqueo(correo)
        if espera:
            raise Throttled(wait=espera, detail=MENSAJE_DE_BLOQUEO)
        try:
            respuesta = super().post(request, *args, **kwargs)
        except AuthenticationFailed:
            bloqueo.registrar_fallo(correo)
            raise
        bloqueo.registrar_exito(correo)
        return respuesta


class RefrescoConLimite(TokenRefreshView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "refresco"
