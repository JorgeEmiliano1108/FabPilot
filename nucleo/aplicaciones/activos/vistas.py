from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import mixins
from rest_framework.response import Response

from aplicaciones.paros.models import Paro
from nucleo_comun.roles import Rol
from nucleo_comun.vistas import VistaDePyme

from .models import Maquina
from .serializadores import MaquinaSerializador
from .tablero import calcular_tablero


class MaquinaVista(mixins.ListModelMixin, mixins.RetrieveModelMixin, VistaDePyme):
    modelo = Maquina
    serializer_class = MaquinaSerializador
    # Matriz §6.1 no lista «ver máquinas»; DESIGN.md P2/P3 y §6.5 (caché de RF-13) fundamentan este reparto [Supuesto].
    roles_por_accion = {
        "list": {Rol.ADMIN, Rol.TECNICO},
        "retrieve": {Rol.ADMIN, Rol.TECNICO},
    }

    def get_queryset(self):
        return super().get_queryset()


class TableroVista(VistaDePyme):
    """P6 (RF-10): indicadores del mes para R-01 (Matriz §6.1). Sin datos no inventa ceros."""

    modelo = Paro
    roles_por_accion = {"list": {Rol.ADMIN}}

    @extend_schema(
        parameters=[
            OpenApiParameter("maquina", OpenApiTypes.INT, required=False, description="Id de máquina; si falta, todas."),
            OpenApiParameter("mes", OpenApiTypes.STR, required=False, description="Mes en formato AAAA-MM; si falta, el actual."),
        ],
        responses={200: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT},
        summary="Indicadores del tablero",
    )
    def list(self, request):
        maquina = request.query_params.get("maquina")
        try:
            maquina = int(maquina) if maquina else None
        except ValueError:
            maquina = None
        # P-S02 (BOLA): una máquina ajena no existe para quien consulta; sin esto el filtro devolvería `sin_datos`.
        if maquina is not None and not Maquina.objects.de(request.user.pyme).filter(pk=maquina).exists():
            from rest_framework.exceptions import NotFound
            raise NotFound("Esa máquina no existe en su PYME.")
        return Response(calcular_tablero(pyme=request.user.pyme, maquina=maquina, mes=request.query_params.get("mes")))
