from rest_framework import serializers

from .models import Aprobacion, Borrador


class AprobacionSerializador(serializers.ModelSerializer[Aprobacion]):
    """ADR 0016: la decisión también es un registro de operación con metadatos y clave entera."""

    class Meta:
        model = Aprobacion
        fields = ("id", "resultado", "pyme", "creado_por_tipo", "creado_por", "creado_en")
        read_only_fields = fields


class BorradorSerializador(serializers.ModelSerializer[Borrador]):
    """Solo campos explícitos (API3:2023), con los metadatos mínimos del ADR 0016.

    `pyme` sale del filtro por token, nunca del cuerpo; se publica como entero para que el
    cliente pueda comprobar a quién pertenece el registro. `aprobacion` es nula mientras no
    haya decisión y lleva la procedencia de quien decidió cuando la hay.
    """

    aprobacion = AprobacionSerializador(read_only=True, allow_null=True)

    class Meta:
        model = Borrador
        fields = ("id", "maquina", "alerta", "descripcion", "cantidad", "monto", "estado",
                  "pyme", "creado_por_tipo", "creado_por", "creado_en", "aprobacion")
        read_only_fields = fields
