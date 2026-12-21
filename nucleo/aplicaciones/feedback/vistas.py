"""S7 - API de Feedback y metricas de calidad. PYME del token, roles acotados."""
from typing import Any

from django.apps import apps
from django.db import IntegrityError
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from aplicaciones.cuentas.autenticado import pyme_del_usuario, usuario_de
from nucleo_comun.errores import Conflicto
from nucleo_comun.permisos import RolPermitido
from nucleo_comun.roles import Rol

from . import servicio
from .models import Feedback

class SolicitudFeedback(serializers.Serializer[Any]):
    tipo = serializers.ChoiceField(choices=("utilidad", "repuesto"))
    referencia_id = serializers.IntegerField(min_value=1)
    valor = serializers.ChoiceField(choices=("util", "no_util", "correcto", "incorrecto"))
    nota = serializers.CharField(max_length=500, allow_blank=True, required=False, default="")

    def validate(self, datos: dict[str, Any]) -> dict[str, Any]:
        permitidos = ("util", "no_util") if datos["tipo"] == "utilidad" else ("correcto", "incorrecto")
        if datos["valor"] not in permitidos:
            raise serializers.ValidationError("Valor no válido para este tipo.")
        return datos


class FeedbackVista(APIView):
    permission_classes = [RolPermitido]
    action = "create"
    roles_por_accion = {"create": {Rol.ADMIN, Rol.TECNICO}}

    @extend_schema(request=SolicitudFeedback, responses={201: None}, summary="Dejar feedback sobre el Asistente")
    def post(self, request: Request) -> Response:
        usuario = usuario_de(request)
        pyme = pyme_del_usuario(request)
        esquema = SolicitudFeedback(data=request.data)
        esquema.is_valid(raise_exception=True)
        datos = esquema.validated_data
        if datos["tipo"] == "repuesto" and usuario.rol != Rol.ADMIN:
            raise PermissionDenied("Solo R-01 puede opinar del Repuesto.")
        modelo_ref = apps.get_model("alertas", "Alerta") if datos["tipo"] == "utilidad" \
            else apps.get_model("ordenes", "Borrador")
        if not modelo_ref.objects.de(pyme).filter(pk=datos["referencia_id"]).exists():
            raise NotFound("Ese objeto no existe en tu PYME.")
        try:
            Feedback.objects.create(
                pyme=pyme, usuario=usuario, tipo=datos["tipo"],
                referencia_id=datos["referencia_id"], valor=datos["valor"],
                nota=servicio.enmascarar(datos["nota"], pyme),
            )
        except IntegrityError:
            raise Conflicto("Ya dejaste tu opinión sobre este objeto.") from None
        return Response({"tipo": datos["tipo"], "referencia_id": datos["referencia_id"], "valor": datos["valor"]},
                        status=status.HTTP_201_CREATED)


class MetricasVista(APIView):
    permission_classes = [RolPermitido]
    action = "retrieve"
    roles_por_accion = {"retrieve": {Rol.ADMIN}}

    @extend_schema(responses={200: None}, summary="Métricas de calidad de la PYME (tipo Lanham)")
    def get(self, request: Request) -> Response:
        return Response(servicio.metricas(pyme_del_usuario(request)))
