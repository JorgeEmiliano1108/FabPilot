from decimal import Decimal

from drf_spectacular.utils import extend_schema
from rest_framework import mixins, status
from rest_framework.decorators import action
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response

from aplicaciones.alertas.models import Alerta
from nucleo_comun.vistas import VistaDePyme
from nucleo_comun.roles import Rol

from .models import Maquina
from .serializadores import MaquinaAltaSerializador, MaquinaSerializador


class DatosDeMaquinaInvalidos(APIException):
    """422 con detalle genérico: los errores de campo no se devuelven al cliente (API3:2023)."""

    status_code = 422
    default_detail = "Los datos de la máquina no son válidos."
    default_code = "maquina_invalida"


class MaquinaVista(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin, VistaDePyme):
    modelo = Maquina
    serializer_class = MaquinaSerializador
    # Matriz §6.1 no lista «ver máquinas»; DESIGN.md P2/P3 y §6.5 (caché de RF-13) fundamentan este reparto [Supuesto].
    roles_por_accion = {
        "list": {Rol.ADMIN, Rol.TECNICO},
        "retrieve": {Rol.ADMIN, Rol.TECNICO},
        "create": {Rol.ADMIN},  # Matriz §6.1: registrar máquinas y umbrales es solo R-01
        "panel": {Rol.ADMIN, Rol.TECNICO},  # ADR 0033: panel de componentes por PYME
    }

    def get_serializer_class(self):
        if self.action == "create":
            return MaquinaAltaSerializador
        return MaquinaSerializador

    @extend_schema(request=MaquinaAltaSerializador, responses={201: MaquinaSerializador},
                   summary="Registrar una Máquina (solo R-01)")
    def create(self, request, *args, **kwargs):
        alta = self.get_serializer(data=request.data)
        try:
            alta.is_valid(raise_exception=True)
        except ValidationError:
            raise DatosDeMaquinaInvalidos() from None
        maquina = alta.save(pyme=request.user.pyme)  # la PYME nunca viene del cuerpo
        return Response(MaquinaSerializador(maquina).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"], url_path="panel")
    def panel(self, request):
        """ADR 0033: una fila por Máquina de la PYME con su nivel de riesgo actual.

        El riesgo se deriva de la última Alerta (C-03 ya la tiene). Sin Alerta no hay
        evaluación: el nivel es `sin_dato` y nunca `bajo`, para no confundir ausencia de
        información con riesgo bajo (CONTEXT.md, DESIGN §6). La última lectura en tiempo
        real exigiría que C-03 llamara a C-06, para lo que no hay clave SA-01 montada en
        el contenedor de Django: se declara no verificable en la Matriz.
        """
        pyme = request.user.pyme
        maquinas = Maquina.objects.de(pyme).order_by("nombre")
        filas = []
        for maquina in maquinas:
            alerta = Alerta.objects.de(pyme).filter(maquina=maquina).order_by("-creada_en").first()
            if alerta is None:
                nivel = "sin_dato"
            elif alerta.puntaje > alerta.umbral:
                nivel = "alto"
            elif alerta.puntaje > alerta.umbral * Decimal("0.75"):
                nivel = "medio"
            else:
                nivel = "bajo"
            filas.append({
                "id": maquina.pk, "nombre": maquina.nombre,
                "marca": maquina.marca, "modelo": maquina.modelo,
                "umbral": str(maquina.umbral), "nivel_de_riesgo": nivel,
                "ultima_lectura": None,
            })
        return Response({"maquinas": filas})
