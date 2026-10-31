from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from nucleo_comun.roles import Rol
from nucleo_comun.vistas import VistaDePyme

from .models import Paro
from .serializadores import LoteParosSerializador


class ParoVista(VistaDePyme):
    modelo = Paro
    serializer_class = LoteParosSerializador
    # Matriz §6.1: registrar un paro sin conexión lo hace solo R-04 [propuesto, RF-13].
    roles_por_accion = {"sincronizar": {Rol.TECNICO}}

    @action(detail=False, methods=["post"], url_path="sincronizar")
    def sincronizar(self, request):
        """Esqueleto: la sincronización (UUID idempotente, captured_at/received_at, reglas §3.3) es HU-13."""
        return Response({"detalle": "La sincronización de paros aún no está implementada."}, status=status.HTTP_501_NOT_IMPLEMENTED)
