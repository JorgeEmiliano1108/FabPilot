from typing import Any

from django.utils import timezone
from rest_framework import serializers

from .models import UMBRAL_POR_DEFECTO, Maquina


class MaquinaSerializador(serializers.ModelSerializer[Maquina]):
    """Lista explícita de campos, solo lectura (API3:2023, RF-03: el umbral es solo lectura en la app)."""

    class Meta:
        model = Maquina
        fields = ["id", "nombre", "umbral"]
        read_only_fields = fields


class MaquinaAltaSerializador(serializers.ModelSerializer[Maquina]):
    """Escritura del alta (R-01). Nunca acepta `pyme`: la fija el token del servidor.

    `umbral` es opcional (ADR 0062): en Modo Básico la app no lo pide y el servidor aplica
    `UMBRAL_POR_DEFECTO`. Sigue sin poder elegirse por el cliente más allá del alta.
    """

    class Meta:
        model = Maquina
        fields = ["nombre", "numero_serie", "marca", "modelo", "fecha_compra", "umbral"]
        extra_kwargs = {
            "numero_serie": {"required": False, "allow_null": True},
            "marca": {"required": False, "allow_blank": True},
            "modelo": {"required": False, "allow_blank": True},
            "fecha_compra": {"required": False, "allow_null": True},
            "umbral": {"required": False},
        }

    def create(self, validated_data: dict[str, Any]) -> Maquina:
        validated_data.setdefault("umbral", UMBRAL_POR_DEFECTO)
        return super().create(validated_data)

    def validate_numero_serie(self, valor: Any) -> Any:
        if valor:
            pyme = self.context["request"].user.pyme
            if Maquina.objects.de(pyme).filter(numero_serie=valor).exists():
                raise serializers.ValidationError("Ese número de serie ya está registrado en tu PYME.")
        return valor

    def validate_fecha_compra(self, valor: Any) -> Any:
        if valor and valor > timezone.localdate():
            raise serializers.ValidationError("La fecha de compra no puede ser futura.")
        return valor
