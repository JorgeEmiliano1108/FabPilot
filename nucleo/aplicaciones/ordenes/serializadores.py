from rest_framework import serializers

from .models import Borrador


class BorradorSerializador(serializers.ModelSerializer):
    """Solo campos explícitos (API3:2023): sin la PYME ni los metadatos internos."""

    class Meta:
        model = Borrador
        fields = ("id", "maquina", "descripcion", "cantidad", "monto", "estado")
        read_only_fields = fields
