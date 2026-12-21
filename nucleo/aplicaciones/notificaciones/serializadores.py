from typing import Any

from rest_framework import serializers

from .contexto import contexto_de
from .models import Notificacion


class NotificacionSerializador(serializers.ModelSerializer[Notificacion]):
    """Superficie pública mínima: nunca `pyme`, nunca `referencia_id` (§6, API3:2023)."""

    contexto = serializers.SerializerMethodField()

    class Meta:
        model = Notificacion
        fields = ["id", "tipo", "titulo", "cuerpo", "leida", "creado", "contexto"]
        read_only_fields = fields

    def get_contexto(self, obj: Any) -> Any:
        return contexto_de(obj.referencia_id)
