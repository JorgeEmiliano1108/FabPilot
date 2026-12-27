from typing import Any

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .sesiones import CLAVE_DE_VERSION


class TokenConRol(TokenObtainPairSerializer):
    """El rol viaja en el token solo para que la app muestre u oculte; Django decide en cada petición (MASVS-AUTH)."""

    @classmethod
    def get_token(cls, usuario: Any) -> Any:
        token = super().get_token(usuario)
        token["rol"] = usuario.rol
        token[CLAVE_DE_VERSION] = usuario.version_de_sesion
        return token


class ParDeTokens(serializers.Serializer[Any]):
    """Lo que devuelve `POST /api/v1/auth/token/`: el par de tokens que la app guarda en el almacén seguro (DT-51).

    Existe para el contrato: sin él, drf-spectacular publicaría solo los campos de la petición (correo y contraseña) y
    la app no tendría contra qué comprobar el `access`/`refresh` que lee (S8a).
    """

    access = serializers.CharField(read_only=True)
    refresh = serializers.CharField(read_only=True)


class CambioDeClave(serializers.Serializer[Any]):
    """La cuenta va en el contexto; la nueva pasa por las mismas validaciones del alta."""

    actual = serializers.CharField(write_only=True, style={"input_type": "password"})
    nueva = serializers.CharField(write_only=True, style={"input_type": "password"})

    def validate(self, datos: dict[str, Any]) -> dict[str, Any]:
        cuenta = self.context["cuenta"]
        if not cuenta.check_password(datos["actual"]):
            raise serializers.ValidationError({"actual": "La contraseña actual no es correcta."})
        if datos["nueva"] == datos["actual"]:
            raise serializers.ValidationError({"nueva": "La nueva debe ser distinta de la actual."})
        try:
            validate_password(datos["nueva"], cuenta)
        except ValidationError as error:
            raise serializers.ValidationError({"nueva": error.messages}) from None
        return datos


class PerfilSerializador(serializers.Serializer[Any]):
    """Solo lo que la app muestra de la sesión (DESIGN.md P1/P2): sin correo, sin identificadores, sin claves (API3:2023)."""

    nombre = serializers.CharField(read_only=True)
    rol = serializers.CharField(read_only=True)
    pyme = serializers.CharField(read_only=True, allow_null=True)
    asistente_habilitado = serializers.BooleanField(read_only=True)
    debe_cambiar_clave = serializers.BooleanField(read_only=True)
