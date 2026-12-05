"""S1 · Bandeja de ingestas de R-01. C-03 solo encola y muestra; C-11 extrae."""
from django.conf import settings
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.decorators import action
from rest_framework.response import Response

from nucleo_comun.roles import Rol
from nucleo_comun.vistas import VistaDePyme

from .fuentes import hosts_permitidos, url_aceptable
from .models import IngestaDeManual


class SolicitudIngesta(serializers.Serializer):
    url = serializers.URLField(max_length=500)
    marca = serializers.CharField(max_length=80)
    modelo = serializers.CharField(max_length=80)


class IngestaSerializador(serializers.ModelSerializer):
    class Meta:
        model = IngestaDeManual
        fields = ["id", "url", "marca", "modelo", "estado", "fuente", "hash_contenido",
                  "paginas", "documento_id", "error_codigo", "creado_en"]
        read_only_fields = fields


class IngestaVista(VistaDePyme):
    modelo = IngestaDeManual
    serializer_class = IngestaSerializador
    roles_por_accion = {
        "list": {Rol.ADMIN}, "retrieve": {Rol.ADMIN}, "create": {Rol.ADMIN}, "vista_previa": {Rol.ADMIN},
    }

    def get_queryset(self):
        return super().get_queryset().order_by("-creado_en")

    def list(self, request):
        return Response(self.get_serializer(self.get_queryset(), many=True).data)

    def retrieve(self, request, pk=None):
        return Response(self.get_serializer(self.get_object()).data)

    @extend_schema(request=SolicitudIngesta, responses={202: IngestaSerializador}, summary="Encolar una Ingesta de Manual")
    def create(self, request):
        if not settings.INGESTA_HABILITADA:
            return Response({"detalle": "La ingesta web está deshabilitada."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        esquema = SolicitudIngesta(data=request.data)
        esquema.is_valid(raise_exception=True)
        datos = esquema.validated_data
        correcto, motivo = url_aceptable(datos["url"], hosts_permitidos())
        if not correcto:
            return Response({"detalle": f"El host no está en la allowlist ({motivo})."}, status=status.HTTP_400_BAD_REQUEST)
        ingesta = IngestaDeManual.objects.create(
            pyme=request.user.pyme, solicitado_por=request.user,
            url=datos["url"], marca=datos["marca"], modelo=datos["modelo"],
        )
        return Response(self.get_serializer(ingesta).data, status=status.HTTP_202_ACCEPTED)

    @action(detail=True, methods=["get"], url_path="vista-previa")
    @extend_schema(responses={200: None}, summary="Markdown de una Ingesta antes de aprobarla")
    def vista_previa(self, request, pk=None):
        ingesta = self.get_object()
        return Response({
            "id": ingesta.pk, "estado": ingesta.estado, "markdown": ingesta.markdown,
            "fuente": ingesta.fuente, "url": ingesta.url, "hash_contenido": ingesta.hash_contenido,
            "paginas": ingesta.paginas, "metadatos": ingesta.metadatos,
            "documento_id": ingesta.documento_id, "error_codigo": ingesta.error_codigo,
        })
