from rest_framework import serializers

from .models import Notificacion


class NotificacionSerializador(serializers.ModelSerializer):
    """Superficie pública mínima: nunca `pyme`, nunca `referencia_id` (§6, API3:2023)."""

    class Meta:
        model = Notificacion
        fields = ["id", "tipo", "titulo", "cuerpo", "leida", "creado"]
        read_only_fields = fields
