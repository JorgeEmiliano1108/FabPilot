"""API de notificaciones: listado y conteo de sin leer para R-01 y R-04; marcar como leída.

Sin PATCH ni DELETE: la bandeja es de solo lectura más la acción explícita `leer`.
"""
from typing import Any

from django.db.models import QuerySet
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, serializers
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from nucleo_comun.roles import Rol
from nucleo_comun.vistas import VistaDePyme

from .models import Notificacion
from .serializadores import NotificacionSerializador

LECTURA = {Rol.ADMIN, Rol.TECNICO}


class ConteoDeNotificaciones(serializers.Serializer[Any]):
    cantidad = serializers.IntegerField()


class NotificacionVista(mixins.ListModelMixin, VistaDePyme):
    modelo = Notificacion
    serializer_class = NotificacionSerializador
    roles_por_accion = {
        "list": LECTURA,
        "sin_leer": LECTURA,
        "leer": LECTURA,
        "leer_todas": LECTURA,
    }

    def get_queryset(self) -> QuerySet[Notificacion]:
        return super().get_queryset().order_by("-creado")

    @extend_schema(responses={200: ConteoDeNotificaciones}, summary="Notificaciones sin leer de la PYME")
    @action(detail=False, methods=["get"], url_path="sin-leer")
    def sin_leer(self, request: Request) -> Response:
        return Response({"cantidad": self.get_queryset().filter(leida=False).count()})

    @extend_schema(request=None, responses={200: ConteoDeNotificaciones}, summary="Marcar todas como leídas")
    @action(detail=False, methods=["post"], url_path="leer-todas")
    def leer_todas(self, request: Request) -> Response:
        cantidad = self.get_queryset().filter(leida=False).update(leida=True)
        return Response({"cantidad": cantidad})

    @extend_schema(request=None, responses={200: NotificacionSerializador}, summary="Marcar como leída")
    @action(detail=True, methods=["post"], url_path="leer")
    def leer(self, request: Request, pk: str | None = None) -> Response:
        notificacion = self.get_object()  # otra PYME no existe: 404 (RF-02)
        notificacion.leida = True
        notificacion.save(update_fields=["leida"])
        return Response(self.get_serializer(notificacion).data)
