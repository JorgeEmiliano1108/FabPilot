"""S1/S3 · Bandeja de ingestas de R-04. C-03 encola, organiza y muestra; C-11 extrae."""
from typing import Any

from django.conf import settings
from django.db import transaction
from django.db.models import QuerySet
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.decorators import action
from rest_framework.exceptions import ParseError
from rest_framework.request import Request
from rest_framework.response import Response

from aplicaciones.cuentas.autenticado import pyme_del_usuario, usuario_de
from nucleo_comun.errores import Conflicto, ServicioNoDisponible
from nucleo_comun.roles import Rol
from nucleo_comun.vistas import VistaDePyme

from . import servicio
from .fuentes import hosts_permitidos, url_aceptable
from .models import IngestaDeManual


class SolicitudIngesta(serializers.Serializer[Any]):
    url = serializers.URLField(max_length=500)
    marca = serializers.CharField(max_length=80)
    modelo = serializers.CharField(max_length=80)


class TareaSerializador(serializers.Serializer[Any]):
    id = serializers.IntegerField(required=False)
    tarea = serializers.CharField(max_length=120)
    como = serializers.CharField(max_length=200, allow_blank=True, required=False, default="")
    cada_cuanto = serializers.CharField(max_length=40)
    unidad = serializers.CharField(max_length=16, allow_blank=True, required=False, default="")
    pagina = serializers.IntegerField(min_value=0, required=False, allow_null=True)
    confianza = serializers.FloatField(min_value=0, max_value=1, required=False, default=0)
    texto = serializers.CharField(max_length=300, allow_blank=True, required=False, default="")
    confirmada = serializers.BooleanField(default=False)


class SolicitudTareas(serializers.Serializer[Any]):
    tareas = TareaSerializador(many=True, max_length=50)  # type: ignore[call-arg]  # `max_length` llega a ListSerializer; los stubs no lo declaran


class SolicitudConsulta(serializers.Serializer[Any]):
    pregunta = serializers.CharField(max_length=500)


class IngestaSerializador(serializers.ModelSerializer[IngestaDeManual]):
    class Meta:
        model = IngestaDeManual
        fields = ["id", "url", "marca", "modelo", "estado", "fuente", "hash_contenido",
                  "paginas", "tareas", "documento_id", "error_codigo", "creado_en"]
        read_only_fields = fields


class IngestaVista(VistaDePyme):
    modelo = IngestaDeManual
    serializer_class = IngestaSerializador
    roles_por_accion = {
        "list": {Rol.TECNICO}, "retrieve": {Rol.TECNICO}, "create": {Rol.TECNICO},
        "vista_previa": {Rol.TECNICO}, "tareas": {Rol.TECNICO}, "consultar": {Rol.TECNICO},
    }

    def get_queryset(self) -> QuerySet[IngestaDeManual]:
        return super().get_queryset().order_by("-creado_en")

    def list(self, request: Request) -> Response:
        return Response(self.get_serializer(self.get_queryset(), many=True).data)

    def retrieve(self, request: Request, pk: str | None = None) -> Response:
        return Response(self.get_serializer(self.get_object()).data)

    @extend_schema(request=SolicitudIngesta, responses={202: IngestaSerializador}, summary="Encolar una Ingesta de Manual")
    def create(self, request: Request) -> Response:
        if not settings.INGESTA_HABILITADA:
            raise ServicioNoDisponible("La ingesta web está deshabilitada.")
        esquema = SolicitudIngesta(data=request.data)
        esquema.is_valid(raise_exception=True)
        datos = esquema.validated_data
        correcto, motivo = url_aceptable(datos["url"], hosts_permitidos())
        if not correcto:
            raise ParseError(f"El host no está en la allowlist ({motivo}).")
        ingesta = IngestaDeManual.objects.create(
            pyme=pyme_del_usuario(request), solicitado_por=usuario_de(request),
            url=datos["url"], marca=datos["marca"], modelo=datos["modelo"],
        )
        return Response(self.get_serializer(ingesta).data, status=status.HTTP_202_ACCEPTED)

    @action(detail=True, methods=["get"], url_path="vista-previa")
    @extend_schema(responses={200: None}, summary="Markdown de una Ingesta antes de aprobarla")
    def vista_previa(self, request: Request, pk: str | None = None) -> Response:
        ingesta = self.get_object()
        return Response({
            "id": ingesta.pk, "estado": ingesta.estado, "markdown": ingesta.markdown,
            "fuente": ingesta.fuente, "url": ingesta.url, "hash_contenido": ingesta.hash_contenido,
            "paginas": ingesta.paginas, "metadatos": ingesta.metadatos,
            "documento_id": ingesta.documento_id, "error_codigo": ingesta.error_codigo,
        })

    @action(detail=True, methods=["get", "patch"], url_path="tareas")
    @extend_schema(responses={200: TareaSerializador(many=True)}, summary="Tareas extraídas, editables por R-04")
    def tareas(self, request: Request, pk: str | None = None) -> Response:
        ingesta = self.get_object()
        if request.method == "GET":
            return Response(ingesta.tareas)
        if ingesta.estado != IngestaDeManual.Estado.PENDIENTE:
            raise Conflicto("Solo se pueden editar tareas pendientes de revisión.")
        esquema = SolicitudTareas(data=request.data)
        esquema.is_valid(raise_exception=True)
        from aplicaciones.bitacora.models import Entrada
        with transaction.atomic():  # las tareas y su bitácora, juntas o nada (DT-37)
            ingesta.tareas = esquema.validated_data["tareas"]
            ingesta.save(update_fields=["tareas", "actualizado_en"])
            Entrada.objects.create(
                pyme=pyme_del_usuario(request), actor_tipo=Entrada.ActorTipo.PERSONA, usuario=usuario_de(request),
                accion="editar tareas de ingesta", referencia=f"ingesta:{ingesta.pk}",
            )
        return Response(ingesta.tareas)

    @action(detail=True, methods=["post"], url_path="consultar")
    @extend_schema(request=SolicitudConsulta, responses={200: None},
                   summary="Consultar el borrador antes de inyectarlo (citas I-)")
    def consultar(self, request: Request, pk: str | None = None) -> Response:
        ingesta = self.get_object()
        esquema = SolicitudConsulta(data=request.data)
        esquema.is_valid(raise_exception=True)
        return Response(servicio.consultar_borrador(ingesta, esquema.validated_data["pregunta"]))
