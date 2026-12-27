"""Lo que queda de las compras (ADR 0069): la lista vacía que piden las apps anteriores a la 0.1.5.
Se retira cuando ya no quede ninguna instalada."""
from drf_spectacular.utils import extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from nucleo_comun.permisos import RolPermitido
from nucleo_comun.roles import Rol


class BorradoresRetiradosVista(APIView):
    permission_classes = [RolPermitido]
    action = "list"
    roles_por_accion = {"list": {Rol.TECNICO}}

    @extend_schema(responses={200: {"type": "array", "items": {}}}, deprecated=True,
                   summary="Siempre vacía: las compras se retiraron (ADR 0069)")
    def get(self, request: Request) -> Response:
        return Response([])
