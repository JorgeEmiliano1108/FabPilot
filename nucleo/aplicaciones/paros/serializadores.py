from typing import Any, cast

from drf_spectacular.utils import extend_schema_serializer
from rest_framework import serializers

from aplicaciones.activos.models import Maquina

from .models import Paro


class ParoDelLoteSerializador(serializers.Serializer[Any]):
    """RF-13: el dispositivo manda identificador, dos tiempos y los datos del paro; nunca la PYME."""

    uuid_cliente = serializers.UUIDField()
    maquina_id = serializers.IntegerField(min_value=1)
    inicio = serializers.DateTimeField()
    fin = serializers.DateTimeField(required=False, allow_null=True)
    tipo = serializers.ChoiceField(choices=Paro.Tipo.choices)
    causa = serializers.CharField(max_length=200, min_length=1, trim_whitespace=True)
    captured_at = serializers.DateTimeField()

    def validate(self, datos: dict[str, Any]) -> dict[str, Any]:
        if datos.get("fin") is not None and datos["fin"] <= datos["inicio"]:
            raise serializers.ValidationError("El fin debe ser posterior al inicio.")
        return datos


class LoteParosSerializador(serializers.Serializer[Any]):
    """Un lote acotado y sin UUID repetidos: un cuerpo grande no puede agotar el servidor (API4:2023)."""

    paros = ParoDelLoteSerializador(many=True)
    enviado_en = serializers.DateTimeField(
        required=False, help_text="Hora del dispositivo al enviar el lote; con ella se mide el desfase de su reloj.")

    def validate_paros(self, paros: Any) -> Any:
        if not paros:
            raise serializers.ValidationError("El lote está vacío.")
        if len(paros) > 100:
            raise serializers.ValidationError("Un lote no puede traer más de 100 paros.")
        uuids = [str(p["uuid_cliente"]) for p in paros]
        if len(set(uuids)) != len(uuids):
            raise serializers.ValidationError("El lote repite un uuid_cliente.")
        return paros


class ParoSerializador(serializers.ModelSerializer[Paro]):
    """RF-05: inicio, fin, tipo y causa. `fin` posterior a `inicio` o abierto (null)."""

    maquina = serializers.PrimaryKeyRelatedField(queryset=Maquina.objects.none())
    # `unique=True` del modelo inyecta UniqueValidator sobre `objects.all()`, que PymeManager rechaza.
    # Unicidad se valida en la vista dentro de la PYME (create) y en la base como respaldo.
    uuid_cliente = serializers.UUIDField(required=False)

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        pyme = self.context.get("pyme")
        if pyme is not None:
            campo = cast("serializers.PrimaryKeyRelatedField[Maquina]", self.fields["maquina"])
            campo.queryset = Maquina.objects.de(pyme)

    class Meta:
        model = Paro
        fields = ["id", "uuid_cliente", "maquina", "inicio", "fin", "tipo", "causa", "requiere_revision"]
        read_only_fields = ["requiere_revision"]

    def validate(self, datos: dict[str, Any]) -> dict[str, Any]:
        inicio, fin = datos.get("inicio"), datos.get("fin")
        if fin is not None and inicio is not None and fin <= inicio:
            raise serializers.ValidationError("El fin debe ser posterior al inicio.")
        return datos


class ParoDeHistorialSerializador(serializers.Serializer[Any]):
    """Fila del historial: a diferencia de `ParoSerializador`, la máquina viaja como `maquina_id` (DT-133)."""

    id = serializers.IntegerField()
    maquina_id = serializers.IntegerField()
    inicio = serializers.DateTimeField()
    fin = serializers.DateTimeField(allow_null=True)
    tipo = serializers.ChoiceField(choices=Paro.Tipo.choices)
    causa = serializers.CharField()
    requiere_revision = serializers.BooleanField()


@extend_schema_serializer(many=False)
class PaginaDeParosSerializador(serializers.Serializer[Any]):
    """RF-21: forma real de GET /api/v1/paros/ (página con total), no la tabla entera."""

    total = serializers.IntegerField()
    offset = serializers.IntegerField()
    limite = serializers.IntegerField()
    paros = ParoDeHistorialSerializador(many=True)


class CerrarParoSerializador(serializers.Serializer[Any]):
    """RF-05: cerrar un paro abierto solo requiere la hora de fin."""

    fin = serializers.DateTimeField()


class CorregirParoSerializador(serializers.Serializer[Any]):
    """RF-05: el Técnico corrige un paro ya cerrado. Nunca cambia máquina, inicio ni PYME."""

    fin = serializers.DateTimeField(required=False)
    tipo = serializers.ChoiceField(choices=Paro.Tipo.choices, required=False)
    causa = serializers.CharField(max_length=200, required=False)

    def validate(self, datos: dict[str, Any]) -> dict[str, Any]:
        if not datos:
            raise serializers.ValidationError("Envía al menos un campo para corregir.")
        return datos
