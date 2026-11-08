"""Acceso y refresco de tokens con bloqueo por intentos (RF-01, DT-04) y límite de ritmo por IP (API4:2023)."""
from django.contrib.auth import get_user_model
from django.db import transaction
from drf_spectacular.utils import extend_schema_serializer
from rest_framework.exceptions import AuthenticationFailed, Throttled
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.views import TokenBlacklistView, TokenObtainPairView, TokenRefreshView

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


@extend_schema_serializer(component_name="TokenRefresh")   # conserva el nombre del contrato publicado
# Refresco con rotación (RF-01, DT-04). Cambia dos cosas de simplejwt: (1) un usuario borrado da 401, no un 500 por `DoesNotExist`;
# (2) el uso del refresh es atómico: la restricción única de la lista negra decide qué petición lo gasta, así que dos peticiones
# simultáneas con el mismo refresh no pueden obtener dos refresh nuevos. El docstring es corto porque drf-spectacular lo publica.
class RefrescoRotatorio(TokenRefreshSerializer):
    """Entrega un acceso nuevo y un refresh nuevo; el refresh enviado deja de servir."""

    def validate(self, attrs):
        with transaction.atomic():
            refresh = self.token_class(attrs["refresh"])   # TokenError (401) si está vencido, mal firmado o ya en la lista negra
            usuario = get_user_model().objects.filter(**{api_settings.USER_ID_FIELD: refresh.payload.get(api_settings.USER_ID_CLAIM)}).first()
            if usuario is None or not api_settings.USER_AUTHENTICATION_RULE(usuario):
                raise AuthenticationFailed(self.error_messages["no_active_account"], "no_active_account")
            _, es_el_primer_uso = refresh.blacklist()      # get_or_create: solo una petición lo crea
            if not es_el_primer_uso:
                raise TokenError("Token is blacklisted")
            datos = {"access": str(refresh.access_token)}
            refresh.set_jti()
            refresh.set_exp()
            refresh.set_iat()
            refresh.outstand()
            datos["refresh"] = str(refresh)
            return datos


class RefrescoConLimite(TokenRefreshView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "refresco"
    serializer_class = RefrescoRotatorio


class CierreDeSesion(TokenBlacklistView):
    """Cierra la sesión en el servidor: el refresh enviado queda en la lista negra. El acceso ya emitido vale hasta que venza (15 min)."""
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "refresco"
