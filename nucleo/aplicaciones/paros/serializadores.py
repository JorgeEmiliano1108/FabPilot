"""P3 (consulta) y F-3 (sincronización): serializadores explícitos, campos permitidos solamente."""
from rest_framework import serializers

from .models import Paro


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


class ParoDelDispositivoSerializador(serializers.Serializer):
    uuid_cliente = serializers.UUIDField()
    maquina_id = serializers.IntegerField()
    inicio = serializers.DateTimeField()
    fin = serializers.DateTimeField(required=False, allow_null=True)
    tipo = serializers.ChoiceField(choices=["planificado", "no_planificado"])
    causa = serializers.CharField(max_length=200)
    captured_at = serializers.DateTimeField()


class LoteParosSerializador(serializers.Serializer):
    paros = ParoDelDispositivoSerializador(many=True)


class ResumenSincronizacionSerializador(serializers.Serializer):
    creados = serializers.IntegerField()
    ya_existentes = serializers.IntegerField()
    rechazados = serializers.ListField(child=serializers.CharField())
