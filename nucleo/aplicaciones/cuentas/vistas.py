"""Acceso y refresco de tokens con bloqueo por intentos (RF-01, DT-04) y límite de ritmo por IP (API4:2023).
Los rechazos se registran en `nucleo_comun.errores`; aquí solo se les pone nombre (`marcar`) y los éxitos se registran con `evento`."""
import logging

from django.contrib.auth import get_user_model
from django.db import transaction
from drf_spectacular.utils import extend_schema, extend_schema_serializer
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed, Throttled
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenBlacklistView, TokenObtainPairView, TokenRefreshView

from nucleo_comun.correo import huella
from nucleo_comun import registro
from nucleo_comun.registro import evento, marcar

from . import bloqueo
from .serializadores import ParDeTokens

MENSAJE_DE_BLOQUEO = "Demasiados intentos fallidos. Inténtalo de nuevo más tarde."


class AccesoConBloqueo(TokenObtainPairView):
    """Acceso con bloqueo. El contrato declara el par de tokens de la respuesta, no solo la petición (S8a)."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "acceso"

    @extend_schema(responses=ParDeTokens)
    def post(self, request, *args, **kwargs):
        correo = request.data.get("email") if hasattr(request.data, "get") else None
        ip = registro.ip_de(request)                       # DT-56: la IP la fija C-02, nunca el cliente
        espera = bloqueo.segundos_de_bloqueo(correo, ip)
        if espera:
            raise marcar(Throttled(wait=espera, detail=MENSAJE_DE_BLOQUEO), "acceso_bloqueado", huella=huella(correo))
        try:
            respuesta = super().post(request, *args, **kwargs)
        except AuthenticationFailed as fallo:
            bloqueo.registrar_fallo(correo, ip)
            raise marcar(fallo, "acceso_fallido", huella=huella(correo))
        bloqueo.registrar_exito(correo, ip)
        evento("acceso_correcto", logging.INFO, huella=huella(correo))
        return respuesta


@extend_schema_serializer(component_name="TokenRefresh")   # conserva el nombre del contrato publicado
# Refresco con rotación (RF-01, DT-04). Cambia dos cosas de simplejwt: (1) un usuario borrado da 401, no un 500 por `DoesNotExist`;
# (2) el uso del refresh es atómico: la restricción única de la lista negra decide qué petición lo gasta, así que dos peticiones
# simultáneas con el mismo refresh no pueden obtener dos refresh nuevos. El docstring es corto porque drf-spectacular lo publica.
class RefrescoRotatorio(TokenRefreshSerializer):
    """Entrega un acceso nuevo y un refresh nuevo; el refresh enviado deja de servir."""

    def _anotar_motivo(self, motivo):
        """Deja el motivo del rechazo en la petición para que la vista lo registre (el serializador solo ve una TokenError)."""
        self.context["request"].motivo_refresh = motivo

    @staticmethod
    def _ya_fue_usado(texto):
        """¿La firma es válida y su jti está en la lista negra? Se lee sin verificar el vencimiento ni la lista negra de nuevo."""
        try:
            jti = RefreshToken(texto, verify=False).payload.get(api_settings.JTI_CLAIM)
        except TokenError:
            return False
        return BlacklistedToken.objects.filter(token__jti=jti).exists()

    def validate(self, attrs):
        with transaction.atomic():
            try:
                refresh = self.token_class(attrs["refresh"])   # TokenError (401) si está vencido, mal firmado o ya en la lista negra
            except TokenError:
                self._anotar_motivo("reutilizado" if self._ya_fue_usado(attrs["refresh"]) else "invalido")
                raise
            usuario = get_user_model().objects.filter(**{api_settings.USER_ID_FIELD: refresh.payload.get(api_settings.USER_ID_CLAIM)}).first()
            if usuario is None or not api_settings.USER_AUTHENTICATION_RULE(usuario):
                raise AuthenticationFailed(self.error_messages["no_active_account"], "no_active_account")
            _, es_el_primer_uso = refresh.blacklist()      # get_or_create: solo una petición lo crea
            if not es_el_primer_uso:
                self._anotar_motivo("reutilizado")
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

    def post(self, request, *args, **kwargs):
        try:
            return super().post(request, *args, **kwargs)
        except AuthenticationFailed as rechazo:
            reutilizado = getattr(request, "motivo_refresh", None) == "reutilizado"   # un refresh ya usado puede ser un robo: se distingue
            raise marcar(rechazo, "refresh_reutilizado" if reutilizado else "refresh_rechazado")


class CierreDeSesion(TokenBlacklistView):
    """Cierra la sesión en el servidor: el refresh enviado queda en la lista negra. El acceso ya emitido vale hasta que venza (15 min)."""
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "refresco"

    def post(self, request, *args, **kwargs):
        respuesta = super().post(request, *args, **kwargs)
        evento("cierre_de_sesion", logging.INFO)
        return respuesta


class PerfilSerializador(serializers.Serializer):
    """Solo lo que la app muestra de la sesión (DESIGN.md P1/P2): sin correo, sin identificadores, sin claves (API3:2023)."""

    nombre = serializers.CharField(read_only=True)
    rol = serializers.CharField(read_only=True)
    pyme = serializers.CharField(read_only=True, allow_null=True)


class Perfil(APIView):
    """`GET /api/v1/auth/yo/` (DU-3): quién es la persona que llama. Describe solo a quien presenta el token, así que no existe un objeto
    ajeno que pedir (RF-02). Un token de servicio no es una persona: la autenticación JWT de usuario lo rechaza con 401 (D-23)."""

    permission_classes = [IsAuthenticated]
    serializer_class = PerfilSerializador

    def get(self, request):
        u = request.user
        return Response(PerfilSerializador({"nombre": u.nombre, "rol": u.rol, "pyme": u.pyme.nombre if u.pyme_id else None}).data)
