from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import mixins
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.request import Request
from rest_framework.response import Response

from aplicaciones.cuentas.autenticado import usuario_de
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
    roles_por_accion = {"list": DECIDEN, "retrieve": DECIDEN, "aprobar": DECIDEN, "rechazar": DECIDEN}

    @extend_schema(request=None, responses=RESPUESTAS, summary="Aprobar un borrador",
                   description="Solo R-02 y R-03. Escribe el estado, la decisión y la entrada de bitácora en una transacción.")
    @action(detail=True, methods=["post"])
    def aprobar(self, request: Request, pk: str | None = None) -> Response:
        return self._decidir(request, pk, Decision.APROBAR)

    @extend_schema(request=None, responses=RESPUESTAS, summary="Rechazar un borrador",
                   description="Solo R-02 y R-03. Escribe el estado, la decisión y la entrada de bitácora en una transacción.")
    @action(detail=True, methods=["post"])
    def rechazar(self, request: Request, pk: str | None = None) -> Response:
        return self._decidir(request, pk, Decision.RECHAZAR)

    def _decidir(self, request: Request, pk: str | None, decision: Decision) -> Response:
        if pk is None or not pk.isdigit():
            raise NotFound()
        usuario = usuario_de(request)
        try:
            borrador = decidir_borrador(pyme=usuario.pyme, borrador_id=int(pk), decision=decision, usuario=usuario)
        except BorradorNoEncontrado:
            raise NotFound() from None
        except TransicionInvalida as ya_decidido:
            raise Conflicto(str(ya_decidido)) from None
        return Response(self.get_serializer(borrador).data)
