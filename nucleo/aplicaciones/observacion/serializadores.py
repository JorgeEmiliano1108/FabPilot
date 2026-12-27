"""Entradas del panel del Administrador. Validación en servidor, nunca solo en la app."""
from typing import Any

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from nucleo_comun.roles import Rol

from aplicaciones.activos.models import Maquina
from aplicaciones.activos.serializadores import fecha_no_futura
from aplicaciones.pymes.licencia import exigir_cupo
from aplicaciones.pymes.models import Pyme


class PymeSerializador(serializers.Serializer[Any]):
    nombre = serializers.CharField(max_length=200)

    def create(self, datos: dict[str, Any]) -> Pyme:
        return Pyme.objects.create(**datos)


class UsuarioSerializador(serializers.Serializer[Any]):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, style={"input_type": "password"})
    nombre = serializers.CharField(max_length=150)
    rol = serializers.ChoiceField(choices=[Rol.TECNICO, Rol.ADMINISTRADOR])
    pyme = serializers.PrimaryKeyRelatedField(queryset=Pyme.objects.all(), allow_null=True, required=False)

    def validate_password(self, valor: Any) -> Any:
        validate_password(valor)
        return valor

    def validate(self, datos: dict[str, Any]) -> dict[str, Any]:
        """La misma regla del CheckConstraint, pero como 400: el administrador de la aplicación no tiene PYME
        y cualquier otro rol no existe sin ella (DT-100)."""
        if datos["rol"] == Rol.ADMINISTRADOR and datos.get("pyme") is not None:
            raise serializers.ValidationError({"pyme": "El administrador de la aplicación no pertenece a una PYME."})
        if datos["rol"] != Rol.ADMINISTRADOR and datos.get("pyme") is None:
            raise serializers.ValidationError({"pyme": "Este rol necesita una PYME."})
        return datos

    def create(self, datos: dict[str, Any]) -> Any:  # el modelo de usuario es intercambiable (`get_user_model`)
        return get_user_model().objects.create_user(**datos)


class EstadoDeCuentaSerializador(serializers.Serializer[Any]):
    activo = serializers.BooleanField()


class ClaveDeCuentaSerializador(serializers.Serializer[Any]):
    """La contraseña temporal pasa por las mismas validaciones del alta; la cuenta va en el contexto."""

    password = serializers.CharField(write_only=True, style={"input_type": "password"})

    def validate_password(self, valor: Any) -> Any:
        validate_password(valor, self.context["cuenta"])
        return valor


class MaquinaSerializador(serializers.Serializer[Any]):
    pyme = serializers.PrimaryKeyRelatedField(queryset=Pyme.objects.all())
    nombre = serializers.CharField(max_length=150)
    umbral = serializers.DecimalField(max_digits=3, decimal_places=2, min_value=0, max_value=1)
    numero_serie = serializers.CharField(max_length=80, allow_blank=True, required=False, default="")
    fecha_compra = serializers.DateField()  # ADR 0069: el punto de partida del cálculo

    validate_fecha_compra = staticmethod(fecha_no_futura)

    def create(self, datos: dict[str, Any]) -> Maquina:
        exigir_cupo(datos["pyme"])  # `_AltaVista` ya abre la transacción
        # Sin número de serie se guarda nulo: con "" la segunda Máquina de la PYME chocaba con la regla de unicidad.
        datos["numero_serie"] = datos["numero_serie"] or None
        return Maquina.objects.create(**datos)


class LicenciaSerializador(serializers.Serializer[Any]):
    limite_maquinas = serializers.IntegerField(min_value=0, max_value=10000)
    vence = serializers.DateField(allow_null=True)
