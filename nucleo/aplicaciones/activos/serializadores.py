from rest_framework import serializers

from .models import Maquina


class MaquinaSerializador(serializers.ModelSerializer):
    """Lista explícita de campos, solo lectura (API3:2023, RF-03: el umbral es solo lectura en la app)."""

    class Meta:
        model = Maquina
        fields = ["id", "nombre", "umbral"]
        read_only_fields = fields
