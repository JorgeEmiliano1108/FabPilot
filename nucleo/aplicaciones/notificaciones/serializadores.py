"""P7 / RF-12: serializadores explícitos; nunca exponer la PYME ni datos del destinatario."""
from rest_framework import serializers

from .models import Notificacion


class NotificacionSerializador(serializers.ModelSerializer):
    class Meta:
        model = Notificacion
        fields = ("id", "tipo", "titulo", "leida", "leida_en", "creado_en", "alerta", "borrador")
        read_only_fields = fields
