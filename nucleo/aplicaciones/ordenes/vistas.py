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

# Matriz §6.1: «Aprobar, editar o rechazar un borrador» es de R-02 y R-03 (editar queda fuera de v0.1.0, D-27). Una cuenta de servicio no decide.
DECIDEN = {Rol.JEFE_MANTENIMIENTO, Rol.COMPRAS}


class BorradorVista(VistaDePyme):
    modelo = Borrador
    serializer_class = BorradorSerializador
    roles_por_accion = {"aprobar": DECIDEN, "rechazar": DECIDEN}

    @action(detail=True, methods=["post"])
    def aprobar(self, request, pk=None):
        return self._decidir(request, pk, Decision.APROBAR)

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
