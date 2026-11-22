from rest_framework import serializers

from .models import Borrador


class BorradorSerializador(serializers.ModelSerializer):
    """Solo campos explícitos (API3:2023): sin la PYME ni los metadatos internos."""

    maquina_nombre = serializers.CharField(source="maquina.nombre", read_only=True)
    repuesto_nombre = serializers.CharField(source="repuesto.nombre", read_only=True, default=None)

    class Meta:
        model = Borrador
        fields = ("id", "maquina", "maquina_nombre", "alerta", "descripcion", "repuesto", "repuesto_nombre",
                  "cantidad", "monto", "estado", "editado", "creado_en")
        read_only_fields = fields
