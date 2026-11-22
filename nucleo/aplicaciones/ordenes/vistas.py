from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import mixins
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from nucleo_comun.errores import Conflicto
from nucleo_comun.roles import Rol
from nucleo_comun.vistas import VistaDePyme

from .casos_de_uso import BorradorNoEncontrado, decidir_borrador
from .estados import Decision, TransicionInvalida
from .models import Borrador
from .serializadores import BorradorSerializador

# Matriz §6.1: «Aprobar, editar o rechazar un borrador» es del Administrador (R-01, D-33; editar queda fuera de v0.1.0, D-27). Una cuenta de servicio no decide.
DECIDEN = {Rol.ADMIN}


RESPUESTAS = {
    200: BorradorSerializador,
    401: OpenApiResponse(description="Sin sesión de usuario (un token de servicio tampoco decide)."),
    403: OpenApiResponse(description="El rol no puede decidir borradores."),
    404: OpenApiResponse(description="No existe en la PYME de quien decide."),
    409: OpenApiResponse(description="El borrador ya se decidió; la decisión es final."),
}


class BorradorVista(mixins.ListModelMixin, mixins.RetrieveModelMixin, VistaDePyme):
    modelo = Borrador
    serializer_class = BorradorSerializador
    # P5 es de R-01 (DESIGN.md §8); §6.1 no lista «ver borradores», se deriva de quien los decide [Supuesto].
    roles_por_accion = {
        "list": DECIDEN,
        "retrieve": DECIDEN,
        "aprobar": DECIDEN,
        "rechazar": DECIDEN,
    }

    def get_queryset(self):
        return super().get_queryset().select_related("maquina", "repuesto").order_by("-creado_en")

    @extend_schema(request=None, responses=RESPUESTAS, summary="Aprobar un borrador",
                   description="Solo R-02 y R-03. Escribe el estado, la decisión y la entrada de bitácora en una transacción.")
    @action(detail=True, methods=["post"])
    def aprobar(self, request, pk=None):
        return self._decidir(request, pk, Decision.APROBAR)

    @extend_schema(request=None, responses=RESPUESTAS, summary="Rechazar un borrador",
                   description="Solo R-02 y R-03. Escribe el estado, la decisión y la entrada de bitácora en una transacción.")
    @action(detail=True, methods=["post"])
    def rechazar(self, request, pk=None):
        return self._decidir(request, pk, Decision.RECHAZAR)

    def _decidir(self, request, pk, decision):
        if not str(pk).isdigit():
            raise NotFound()
        try:
            borrador = decidir_borrador(pyme=request.user.pyme, borrador_id=int(pk), decision=decision, usuario=request.user)
        except BorradorNoEncontrado:
            raise NotFound() from None
        except TransicionInvalida as ya_decidido:
            raise Conflicto(str(ya_decidido)) from None
        return Response(self.get_serializer(borrador).data)
