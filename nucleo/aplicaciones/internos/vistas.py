from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .autenticacion import PermisoDeServicio, TokenDeServicio


class AlertaInternaVista(APIView):
    """Endpoint interno para que C-05 cree alertas (SA-03, Matriz §6.2). No se publica en el proxy."""

    authentication_classes = [TokenDeServicio]
    permission_classes = [PermisoDeServicio]
    cuentas_permitidas = {"SA-03"}
    alcance = "alertas:crear"

    @extend_schema(request=None, responses={501: None})
    def post(self, request):
        return Response({"detalle": "La creación de alertas aún no está implementada (HU-05)."}, status=status.HTTP_501_NOT_IMPLEMENTED)
