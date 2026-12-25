"""Quién puede entrar: cuenta activa y PYME sin aislar (DT-42). Lo usan el acceso, el refresco, el admin y cada petición con token."""
from typing import Any

from drf_spectacular.contrib.rest_framework_simplejwt import SimpleJWTScheme
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed
from rest_framework_simplejwt.tokens import Token

from aplicaciones.pymes.aislamiento import esta_aislada

from .sesiones import sesion_vigente


def cuenta_habilitada(usuario: Any) -> bool:
    return usuario is not None and usuario.is_active and not esta_aislada(usuario.pyme_id)


class AutenticacionJWT(JWTAuthentication):
    """El acceso ya emitido vale 15 minutos; se vuelve a comprobar en cada petición para que el corte sea inmediato."""

    def get_user(self, validated_token: Token) -> Any:
        usuario = super().get_user(validated_token)
        if not cuenta_habilitada(usuario) or not sesion_vigente(usuario, validated_token):
            raise AuthenticationFailed("La cuenta no está habilitada.", code="user_inactive")
        return usuario


class EsquemaDeAutenticacionJWT(SimpleJWTScheme):
    """El contrato solo reconoce la clase exacta de simplejwt: sin esto, las rutas saldrían sin `security`."""

    target_class = "aplicaciones.cuentas.habilitada.AutenticacionJWT"
