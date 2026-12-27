from decimal import Decimal

from django.db import transaction
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import mixins, status
from rest_framework.decorators import action
from rest_framework.exceptions import APIException, NotFound, ValidationError
from rest_framework.response import Response

from aplicaciones.alertas.models import Alerta
from aplicaciones.paros.models import Paro
from aplicaciones.pymes.licencia import exigir_cupo
from nucleo_comun.vistas import VistaDePyme
from nucleo_comun.roles import Rol

from . import cliente_telemetria
from .models import Maquina
from .modo import modo_de
from .serializadores import MaquinaAltaSerializador, MaquinaEdicionSerializador, MaquinaSerializador
from .tablero import calcular_tablero


class TableroVista(VistaDePyme):
    """RF-10: indicadores del mes para R-04 (Matriz §6.1). Sin datos no inventa ceros."""

    modelo = Paro
    roles_por_accion = {"list": {Rol.TECNICO}}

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
            raise NotFound("Esa máquina no existe en su PYME.")
        return Response(calcular_tablero(pyme=request.user.pyme, maquina=maquina,
                                          mes=request.query_params.get("mes")))


class DatosDeMaquinaInvalidos(APIException):
    """422 con detalle genérico y solo los NOMBRES de campo (ADR 0016): el mensaje del validador no se devuelve (API3:2023)."""

    status_code = 422
    default_detail = "Los datos de la máquina no son válidos."
    default_code = "maquina_invalida"

    def __init__(self, campos=None):
        super().__init__()
        self.campos = sorted(campos or [])


class MaquinaVista(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin, VistaDePyme):
    modelo = Maquina
    serializer_class = MaquinaSerializador
    # Matriz §6.1 no lista «ver máquinas»; DESIGN.md P2/P3 y §6.5 (caché de RF-13) fundamentan este reparto [Supuesto].
    roles_por_accion = {
        "list": {Rol.TECNICO},
        "retrieve": {Rol.TECNICO},
        "create": {Rol.TECNICO},  # Matriz §6.1: registrar máquinas y umbrales es solo R-04
        "panel": {Rol.TECNICO},  # ADR 0033: panel de componentes por PYME
        "partial_update": {Rol.TECNICO},  # ADR 0069: fecha de compra y costo por hora
    }

    def get_serializer_class(self):
        if self.action == "create":
            return MaquinaAltaSerializador
        return MaquinaSerializador

    @extend_schema(request=MaquinaAltaSerializador, responses={201: MaquinaSerializador, 422: None},
                   summary="Registrar una Máquina (solo R-04)")
    def create(self, request, *args, **kwargs):
        alta = self.get_serializer(data=request.data)
        try:
            alta.is_valid(raise_exception=True)
        except ValidationError as error:
            raise DatosDeMaquinaInvalidos(error.detail.keys()) from None
        with transaction.atomic():
            exigir_cupo(request.user.pyme)
            maquina = alta.save(pyme=request.user.pyme)  # la PYME nunca viene del cuerpo
        return Response(MaquinaSerializador(maquina).data, status=status.HTTP_201_CREATED)

    @extend_schema(request=MaquinaEdicionSerializador, responses={200: MaquinaSerializador, 422: None},
                   summary="Corregir la fecha de compra o el costo por hora (solo R-04)")
    def partial_update(self, request, *args, **kwargs):
        maquina = self.get_object()
        edicion = MaquinaEdicionSerializador(maquina, data=request.data, partial=True)
        try:
            edicion.is_valid(raise_exception=True)
        except ValidationError as error:
            raise DatosDeMaquinaInvalidos(error.detail.keys()) from None
        edicion.save()
        return Response(MaquinaSerializador(maquina).data)

    @action(detail=False, methods=["get"], url_path="panel")
    def panel(self, request):
        """ADR 0033: una fila por Máquina de la PYME con su nivel de riesgo actual.

        El riesgo se deriva de la última Alerta (C-03 ya la tiene). Sin Alerta no hay
        evaluación: el nivel es `sin_dato` y nunca `bajo`, para no confundir ausencia de
        información con riesgo bajo (CONTEXT.md, DESIGN §6).

        `ultima_lectura` viene de C-06 (DT-86) y no de una suposición: una sola consulta por
        panel con SA-01. Si C-06 no responde queda `null`, que la app distingue de «nunca hubo».

        `modo` (ADR 0062) separa la Máquina sin sensores (Básico: se mantiene por fecha de
        compra) de la evaluada (Predictivo). Sin este campo la app no puede explicar la
        ausencia de puntaje y la muestra como un error.

        `calidad` (ND-03) resume las últimas 24 h: aceptadas, rechazadas y motivos. `null`
        cuando C-06 no responde; un objeto con `rechazadas: 0` no es lo mismo que `null`.
        """
        pyme = request.user.pyme
        maquinas = Maquina.objects.de(pyme).order_by("nombre")
        # Una sola llamada a C-06 para todo el panel (DT-86); si no responde, el Modo usa la Alerta.
        ultimas_lecturas = cliente_telemetria.ultimas(pyme.pk)
        # ND-03: la calidad del día también llega en una sola llamada; `{}` es «no se pudo saber».
        calidades = cliente_telemetria.calidad(pyme.pk)
        ultimas_alertas = {a.maquina_id: a for a in Alerta.objects.de(pyme)
                           .order_by("maquina_id", "-creada_en", "-pk").distinct("maquina_id")}
        filas = []
        for maquina in maquinas:
            alerta = ultimas_alertas.get(maquina.pk)
            if alerta is None:
                nivel = "sin_dato"
            elif alerta.puntaje > alerta.umbral:
                nivel = "alto"
            elif alerta.puntaje > alerta.umbral * Decimal("0.75"):
                nivel = "medio"
            else:
                nivel = "bajo"
            ultima_lectura = ultimas_lecturas.get(maquina.pk)
            filas.append({
                "id": maquina.pk, "nombre": maquina.nombre,
                "marca": maquina.marca, "modelo": maquina.modelo,
                "umbral": str(maquina.umbral), "nivel_de_riesgo": nivel,
                "modo": modo_de(ultima_lectura, tiene_alerta=alerta is not None),
                "puntaje": str(alerta.puntaje) if alerta else None,
                "ultima_lectura": ultima_lectura.isoformat() if ultima_lectura else None,
                "calidad": calidades.get(maquina.pk),
            })
        return Response({"maquinas": filas})
