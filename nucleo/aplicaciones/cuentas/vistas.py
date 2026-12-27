"""Acceso y refresco de tokens con bloqueo por intentos (RF-01, DT-04) y límite de ritmo por IP (API4:2023).
Los rechazos se registran en `nucleo_comun.errores`; aquí solo se les pone nombre (`marcar`) y los éxitos se registran con `evento`."""
import logging
from typing import Any, cast

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from drf_spectacular.utils import extend_schema, extend_schema_serializer
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied, Throttled, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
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
from nucleo_comun.registro import evento, ip_de, marcar

from . import bloqueo
from .autenticado import usuario_de
from .clave_demo import CORREOS_DEMO
from .serializadores import CambioDeClave, ParDeTokens, PerfilSerializador, TokenConRol
from .sesiones import cortar_sesiones, sesion_vigente

MENSAJE_DE_BLOQUEO = "Demasiados intentos fallidos. Inténtalo de nuevo más tarde."


class AccesoConBloqueo(TokenObtainPairView):
    """Acceso con bloqueo. El contrato declara el par de tokens de la respuesta, no solo la petición (S8a)."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "acceso"

    @extend_schema(responses=ParDeTokens)
    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        correo = request.data.get("email") if hasattr(request.data, "get") else None
        espera = bloqueo.segundos_de_bloqueo(correo, ip_de(request))
        if espera:
            raise marcar(Throttled(wait=espera, detail=MENSAJE_DE_BLOQUEO), "acceso_bloqueado", huella=huella(correo))
        try:
            respuesta = super().post(request, *args, **kwargs)
        except AuthenticationFailed as fallo:
            bloqueo.registrar_fallo(correo, ip_de(request))
            raise marcar(fallo, "acceso_fallido", huella=huella(correo))
        bloqueo.registrar_exito(correo, ip_de(request))
        evento("acceso_correcto", logging.INFO, huella=huella(correo))
        return respuesta


@extend_schema_serializer(component_name="TokenRefresh")   # conserva el nombre del contrato publicado
# Refresco con rotación (RF-01, DT-04). Cambia dos cosas de simplejwt: (1) un usuario borrado da 401, no un 500 por `DoesNotExist`;
# (2) el uso del refresh es atómico: la restricción única de la lista negra decide qué petición lo gasta, así que dos peticiones
# simultáneas con el mismo refresh no pueden obtener dos refresh nuevos. El docstring es corto porque drf-spectacular lo publica.
class RefrescoRotatorio(TokenRefreshSerializer):
    """Entrega un acceso nuevo y un refresh nuevo; el refresh enviado deja de servir."""

    def _anotar_motivo(self, motivo: str) -> None:
        """Deja el motivo del rechazo en la petición para que la vista lo registre (el serializador solo ve una TokenError)."""
        self.context["request"].motivo_refresh = motivo

    @staticmethod
    def _ya_fue_usado(texto: str) -> bool:
        """¿La firma es válida y su jti está en la lista negra? Se lee sin verificar el vencimiento ni la lista negra de nuevo."""
        try:
            # Los stubs de simplejwt piden `Token | None`; el constructor acepta el texto del refresh.
            jti = RefreshToken(texto, verify=False).payload.get(api_settings.JTI_CLAIM)  # type: ignore[arg-type]
        except TokenError:
            return False
        return BlacklistedToken.objects.filter(token__jti=jti).exists()

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        with transaction.atomic():
            try:
                refresh = self.token_class(attrs["refresh"])   # TokenError (401) si está vencido, mal firmado o ya en la lista negra
            except TokenError:
                self._anotar_motivo("reutilizado" if self._ya_fue_usado(attrs["refresh"]) else "invalido")
                raise
            usuario = get_user_model().objects.filter(**{api_settings.USER_ID_FIELD: refresh.payload.get(api_settings.USER_ID_CLAIM)}).first()
            if usuario is None or not api_settings.USER_AUTHENTICATION_RULE(usuario) or not sesion_vigente(usuario, refresh):
                raise AuthenticationFailed(self.error_messages["no_active_account"], "no_active_account")
            # get_or_create: solo una petición lo crea. Los stubs de simplejwt declaran un BlacklistedToken; devuelve (objeto, creado).
            _, es_el_primer_uso = cast(tuple[Any, bool], refresh.blacklist())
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

    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        try:
            return super().post(request, *args, **kwargs)
        except AuthenticationFailed as rechazo:
            reutilizado = getattr(request, "motivo_refresh", None) == "reutilizado"   # un refresh ya usado puede ser un robo: se distingue
            raise marcar(rechazo, "refresh_reutilizado" if reutilizado else "refresh_rechazado")


class CierreDeSesion(TokenBlacklistView):
    """Cierra la sesión en el servidor: el refresh enviado queda en la lista negra. El acceso ya emitido vale hasta que venza (15 min)."""
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "refresco"

    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        respuesta = super().post(request, *args, **kwargs)
        evento("cierre_de_sesion", logging.INFO)
        return respuesta


class Perfil(APIView):
    """`GET /api/v1/auth/yo/` (DU-3): quién es la persona que llama. Describe solo a quien presenta el token, así que no existe un objeto
    ajeno que pedir (RF-02). Un token de servicio no es una persona: la autenticación JWT de usuario lo rechaza con 401 (D-23)."""

    permission_classes = [IsAuthenticated]
    serializer_class = PerfilSerializador

    def get(self, request: Request) -> Response:
        u = usuario_de(request)
        pyme = u.pyme
        return Response(PerfilSerializador({"nombre": u.nombre, "rol": u.rol, "pyme": pyme.nombre if pyme else None,
                                           "asistente_habilitado": settings.CONVERSACION_HABILITADA,
                                           "debe_cambiar_clave": u.debe_cambiar_clave}).data)


class CambioDeContrasena(APIView):
    """`POST /api/v1/auth/clave/` (DT-144): cada persona cambia la suya. Cierra las demás sesiones y devuelve un par
    nuevo para seguir dentro. Los fallos de la contraseña actual cuentan para el mismo bloqueo del acceso."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "acceso"

    @extend_schema(request=CambioDeClave, responses=ParDeTokens, summary="Cambiar mi contraseña")
    def post(self, request: Request) -> Response:
        usuario = usuario_de(request)
        if usuario.email in CORREOS_DEMO:
            raise PermissionDenied("La cuenta de demostración es compartida: su contraseña no se cambia.")
        espera = bloqueo.segundos_de_bloqueo(usuario.email, ip_de(request))
        if espera:
            raise marcar(Throttled(wait=espera, detail=MENSAJE_DE_BLOQUEO), "acceso_bloqueado", huella=huella(usuario.email))
        esquema = CambioDeClave(data=request.data, context={"cuenta": usuario})
        if not esquema.is_valid():
            if "actual" in esquema.errors:
                bloqueo.registrar_fallo(usuario.email, ip_de(request))
            raise ValidationError(esquema.errors)
        with transaction.atomic():
            usuario.set_password(esquema.validated_data["nueva"])
            usuario.debe_cambiar_clave = False
            usuario.save(update_fields=["password", "debe_cambiar_clave"])
            cortar_sesiones(usuario)
        refresco = cast(RefreshToken, TokenConRol.get_token(usuario))
        evento("clave_cambiada", logging.INFO, huella=huella(usuario.email))
        return Response({"access": str(refresco.access_token), "refresh": str(refresco)})
