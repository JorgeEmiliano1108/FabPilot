from drf_spectacular.utils import extend_schema_serializer
from rest_framework import serializers

from aplicaciones.activos.models import Maquina

from .models import Paro


class ParoDelLoteSerializador(serializers.Serializer):
    """RF-13: el dispositivo manda identificador, dos tiempos y los datos del paro; nunca la PYME."""

    uuid_cliente = serializers.UUIDField()
    maquina_id = serializers.IntegerField(min_value=1)
    inicio = serializers.DateTimeField()
    fin = serializers.DateTimeField(required=False, allow_null=True)
    tipo = serializers.ChoiceField(choices=Paro.Tipo.choices)
    causa = serializers.CharField(max_length=200, min_length=1, trim_whitespace=True)
    captured_at = serializers.DateTimeField()

    def validate(self, datos):
        if datos.get("fin") is not None and datos["fin"] <= datos["inicio"]:
            raise serializers.ValidationError("El fin debe ser posterior al inicio.")
        return datos


class LoteParosSerializador(serializers.Serializer):
    """Un lote acotado y sin UUID repetidos: un cuerpo grande no puede agotar el servidor (API4:2023)."""

    paros = ParoDelLoteSerializador(many=True)

    def validate_paros(self, paros):
        if not paros:
            raise serializers.ValidationError("El lote está vacío.")
        if len(paros) > 100:
            raise serializers.ValidationError("Un lote no puede traer más de 100 paros.")
        uuids = [str(p["uuid_cliente"]) for p in paros]
        if len(set(uuids)) != len(uuids):
            raise serializers.ValidationError("El lote repite un uuid_cliente.")
        return paros


class ParoSerializador(serializers.ModelSerializer):
    """RF-05: inicio, fin, tipo y causa. `fin` posterior a `inicio` o abierto (null)."""

    maquina = serializers.PrimaryKeyRelatedField(queryset=Maquina.objects.none())
    # `unique=True` del modelo inyecta UniqueValidator sobre `objects.all()`, que PymeManager rechaza.
    # Unicidad se valida en la vista dentro de la PYME (create) y en la base como respaldo.
    uuid_cliente = serializers.UUIDField(required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        pyme = self.context.get("pyme")
        if pyme is not None:
            self.fields["maquina"].queryset = Maquina.objects.de(pyme)

    class Meta:
        model = Paro
        fields = ["id", "uuid_cliente", "maquina", "inicio", "fin", "tipo", "causa"]

    def validate(self, datos):
        inicio, fin = datos.get("inicio"), datos.get("fin")
        if fin is not None and inicio is not None and fin <= inicio:
            raise serializers.ValidationError("El fin debe ser posterior al inicio.")
        return datos


@extend_schema_serializer(many=False)
class PaginaDeParosSerializador(serializers.Serializer):
    """RF-21: forma real de GET /api/v1/paros/ (página con total), no la tabla entera."""

    total = serializers.IntegerField()
    offset = serializers.IntegerField()
    limite = serializers.IntegerField()
    paros = ParoSerializador(many=True)


class CerrarParoSerializador(serializers.Serializer):
    """RF-05: cerrar un paro abierto solo requiere la hora de fin."""

    fin = serializers.DateTimeField()


class CorregirParoSerializador(serializers.Serializer):
    """RF-05: el Administrador corrige un paro ya cerrado. Nunca cambia máquina, inicio ni PYME."""

    fin = serializers.DateTimeField(required=False)
    tipo = serializers.ChoiceField(choices=Paro.Tipo.choices, required=False)
    causa = serializers.CharField(max_length=200, required=False)

    def validate(self, datos):
        if not datos:
            raise serializers.ValidationError("Envía al menos un campo para corregir.")
        return datos
