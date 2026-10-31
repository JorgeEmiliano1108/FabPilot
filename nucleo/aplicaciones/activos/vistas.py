from rest_framework import mixins

from nucleo_comun.vistas import VistaDePyme
from nucleo_comun.roles import Rol

from .models import Maquina
from .serializadores import MaquinaSerializador


class MaquinaVista(mixins.ListModelMixin, mixins.RetrieveModelMixin, VistaDePyme):
    modelo = Maquina
    serializer_class = MaquinaSerializador
    # Matriz §6.1 no lista «ver máquinas»; DESIGN.md P2/P3 y §6.5 (caché de RF-13) fundamentan este reparto [Supuesto].
    roles_por_accion = {
        "list": {Rol.ADMIN, Rol.JEFE_MANTENIMIENTO, Rol.TECNICO},
        "retrieve": {Rol.ADMIN, Rol.JEFE_MANTENIMIENTO, Rol.TECNICO},
    }
