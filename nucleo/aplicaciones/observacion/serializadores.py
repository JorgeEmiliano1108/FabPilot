"""Entradas del panel del Vigilante. Validación en servidor, nunca solo en la app."""
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from nucleo_comun.roles import Rol

from aplicaciones.pymes.models import Pyme
from aplicaciones.activos.models import Maquina


class PymeSerializador(serializers.Serializer):
    nombre = serializers.CharField(max_length=200)
    limite_monto = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)

    def create(self, datos):
        return Pyme.objects.create(**datos)


class UsuarioSerializador(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, style={"input_type": "password"})
    nombre = serializers.CharField(max_length=150)
    rol = serializers.ChoiceField(choices=[Rol.ADMIN, Rol.TECNICO, Rol.OPERADOR_PLATAFORMA])
    pyme = serializers.PrimaryKeyRelatedField(queryset=Pyme.objects.all(), allow_null=True, required=False)

    def validate_password(self, valor):
        validate_password(valor)
        return valor

    def create(self, datos):
        return get_user_model().objects.create_user(**datos)


class MaquinaSerializador(serializers.Serializer):
    pyme = serializers.PrimaryKeyRelatedField(queryset=Pyme.objects.all())
    nombre = serializers.CharField(max_length=150)
    umbral = serializers.DecimalField(max_digits=3, decimal_places=2, min_value=0, max_value=1)
    numero_serie = serializers.CharField(max_length=80, allow_blank=True, required=False, default="")

    def create(self, datos):
        return Maquina.objects.create(**datos)
