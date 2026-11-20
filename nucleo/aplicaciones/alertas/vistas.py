from rest_framework import mixins

from nucleo_comun.roles import Rol
from nucleo_comun.vistas import VistaDePyme

from .models import Alerta
from .serializadores import AlertaSerializador


class AlertaVista(mixins.ListModelMixin, mixins.RetrieveModelMixin, VistaDePyme):
    """P4 (RF-06): ver alertas y diagnósticos es de R-01 y R-04 (Matriz §6.1)."""

    modelo = Alerta
    serializer_class = AlertaSerializador
    roles_por_accion = {
        "list": {Rol.ADMIN, Rol.TECNICO},
        "retrieve": {Rol.ADMIN, Rol.TECNICO},
    }

    def get_queryset(self):
        return super().get_queryset().select_related("maquina", "repuesto_sugerido")
