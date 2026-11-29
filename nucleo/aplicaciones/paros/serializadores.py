from rest_framework import serializers

from aplicaciones.activos.models import Maquina

from .models import Paro


class LoteParosSerializador(serializers.Serializer):
    paros = serializers.ListField(child=serializers.DictField())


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
