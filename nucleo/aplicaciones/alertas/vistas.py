"""Observabilidad mínima del Técnico (ADR 0033): listados por PYME."""
from typing import Any

from django.db.models import Prefetch, QuerySet
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import mixins
from rest_framework.request import Request
from rest_framework.response import Response

from nucleo_comun.roles import Rol
from nucleo_comun.vistas import VistaDePyme

from aplicaciones.cuentas.autenticado import pyme_del_usuario

from .models import Alerta, Diagnostico, Evidencia
from .serializadores import AlertaSerializador, DiagnosticoSerializador


LECTURA = {Rol.TECNICO}


def _evidencia(request: Request, camino: str) -> Prefetch[Any]:
    """La Evidencia de todas las filas en una consulta, dentro de la PYME del token."""
    return Prefetch(camino, queryset=Evidencia.objects.de(pyme_del_usuario(request)).order_by("pk"))


class AlertaVista(mixins.ListModelMixin, mixins.RetrieveModelMixin, VistaDePyme):
    modelo = Alerta
    serializer_class = AlertaSerializador
    roles_por_accion = {"list": LECTURA, "retrieve": LECTURA}

    def get_queryset(self) -> QuerySet[Alerta]:
        # La más reciente primero: la app muestra la primera como «última».
        return (super().get_queryset().select_related("maquina", "diagnostico")
                .prefetch_related(_evidencia(self.request, "diagnostico__evidencia_set"))
                .order_by("-creada_en", "-pk"))

    @extend_schema(parameters=[
        OpenApiParameter("maquina_id", OpenApiTypes.INT, description="Solo las alertas de esa máquina."),
    ])
    def list(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return super().list(request, *args, **kwargs)

    def filter_queryset(self, queryset: QuerySet[Alerta]) -> QuerySet[Alerta]:
        maquina_id = self.request.query_params.get("maquina_id", "")
        if self.action == "list" and maquina_id.isdecimal():
            queryset = queryset.filter(maquina_id=int(maquina_id))
        return super().filter_queryset(queryset)


class DiagnosticoVista(mixins.ListModelMixin, mixins.RetrieveModelMixin, VistaDePyme):
    modelo = Diagnostico
    serializer_class = DiagnosticoSerializador
    roles_por_accion = {"list": LECTURA, "retrieve": LECTURA}

    def get_queryset(self) -> QuerySet[Diagnostico]:
        return super().get_queryset().prefetch_related(_evidencia(self.request, "evidencia_set"))
