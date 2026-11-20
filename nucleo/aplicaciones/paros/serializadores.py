from rest_framework import serializers

from .models import Paro


class LoteParosSerializador(serializers.Serializer):
    paros = serializers.ListField(child=serializers.DictField())


class ParoSerializador(serializers.ModelSerializer):
    """P3: lista de paros. La duración se calcula aquí para que la app no repita aritmética de fechas."""

    maquina_nombre = serializers.CharField(source="maquina.nombre", read_only=True)
    duracion_horas = serializers.SerializerMethodField()
    abierto = serializers.SerializerMethodField()

    class Meta:
        model = Paro
        fields = ("id", "maquina", "maquina_nombre", "inicio", "fin", "tipo", "causa",
                  "duracion_horas", "abierto")
        read_only_fields = fields

    def get_duracion_horas(self, paro):
        if paro.fin is None:
            return None
        return round((paro.fin - paro.inicio).total_seconds() / 3600, 2)

    def get_abierto(self, paro):
        return paro.fin is None
