"""S5 · API de Conversaciones. 202 inmediato; el resultado se consulta después."""
from django.conf import settings
from django.core.cache import cache
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import Throttled
from rest_framework.response import Response

from nucleo_comun.permisos import RolPermitido
from nucleo_comun.roles import Rol
from nucleo_comun.vistas import VistaDePyme

from . import servicio
from .models import Conversacion, MensajeDeConversacion

LIMITE_POR_HORA = 20


class SolicitudDeConversacion(serializers.Serializer):
    contexto_tipo = serializers.ChoiceField(choices=("alerta", "mantenimiento"))
    contexto_id = serializers.IntegerField(min_value=1)
    pregunta = serializers.CharField(max_length=500)


class MensajeSerializador(serializers.ModelSerializer):
    class Meta:
        model = MensajeDeConversacion
        fields = ["id", "rol", "contenido", "estado", "citas", "traza_id", "creado_en"]
        read_only_fields = fields


class ConversacionSerializador(serializers.ModelSerializer):
    class Meta:
        model = Conversacion
        fields = ["id", "contexto_tipo", "contexto_id", "estado", "traza_id", "creado_en"]
        read_only_fields = fields


class ConversacionVista(VistaDePyme):
    modelo = Conversacion
    serializer_class = ConversacionSerializador
    roles_por_accion = {
        "list": {Rol.ADMIN, Rol.TECNICO}, "retrieve": {Rol.ADMIN, Rol.TECNICO},
        "create": {Rol.ADMIN, Rol.TECNICO}, "mensajes": {Rol.ADMIN, Rol.TECNICO},
    }

    def get_queryset(self):
        return super().get_queryset().order_by("-creado_en")

    def list(self, request):
        return Response(self.get_serializer(self.get_queryset(), many=True).data)

    def retrieve(self, request, pk=None):
        conversacion = self.get_object()
        mensajes = MensajeDeConversacion.objects.de(request.user.pyme).filter(conversacion=conversacion).order_by("creado_en")
        return Response(MensajeSerializador(mensajes, many=True).data)

    @extend_schema(request=SolicitudDeConversacion, responses={202: ConversacionSerializador},
                   summary="Enviar una pregunta al Asistente")
    def create(self, request):
        if not settings.CONVERSACION_HABILITADA:
            return Response({"detalle": "La Conversación está deshabilitada."}, status=503)
        esquema = SolicitudDeConversacion(data=request.data)
        esquema.is_valid(raise_exception=True)
        clave = f"conversacion:{request.user.pk}"
        usadas = int(cache.get(clave) or 0)
        if usadas >= LIMITE_POR_HORA:
            raise Throttled(detail="Demasiadas preguntas. Inténtalo más tarde.")
        cache.set(clave, usadas + 1, 3600)

        datos = esquema.validated_data
        conversacion = (self.get_queryset().filter(
            usuario=request.user, contexto_tipo=datos["contexto_tipo"], contexto_id=datos["contexto_id"],
            estado=Conversacion.Estado.EN_PROCESO).first())
        if conversacion is None:
            conversacion = Conversacion.objects.create(
                pyme=request.user.pyme, usuario=request.user,
                contexto_tipo=datos["contexto_tipo"], contexto_id=datos["contexto_id"],
            )
        mensaje = servicio.enviar_mensaje(conversacion, datos["pregunta"])
        servicio.lanzar(lambda: servicio.procesar_mensaje(mensaje))
        return Response({
            "id": conversacion.pk, "mensaje_id": mensaje.pk, "estado": mensaje.estado,
        }, status=status.HTTP_202_ACCEPTED)

    @action(detail=True, methods=["post"], url_path="mensajes")
    @extend_schema(request=SolicitudDeConversacion, responses={202: None}, summary="Continuar una conversación")
    def mensajes(self, request, pk=None):
        conversacion = self.get_object()
        esquema = SolicitudDeConversacion(data=request.data)
        esquema.is_valid(raise_exception=True)
        if (esquema.validated_data["contexto_tipo"] != conversacion.contexto_tipo
                or esquema.validated_data["contexto_id"] != conversacion.contexto_id):
            return Response({"detalle": "El contexto no coincide con esta conversación."}, status=400)
        mensaje = servicio.enviar_mensaje(conversacion, esquema.validated_data["pregunta"])
        servicio.lanzar(lambda: servicio.procesar_mensaje(mensaje))
        return Response({"id": conversacion.pk, "mensaje_id": mensaje.pk, "estado": mensaje.estado},
                        status=status.HTTP_202_ACCEPTED)
