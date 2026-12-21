"""S5 · API de Conversaciones. 202 inmediato; el resultado se consulta después."""
from typing import Any

from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.db.models import QuerySet
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, Throttled, ValidationError
from rest_framework.request import Request
from rest_framework.response import Response

from aplicaciones.cuentas.autenticado import pyme_del_usuario, usuario_de
from nucleo_comun.errores import ServicioNoDisponible
from nucleo_comun.roles import Rol
from nucleo_comun.vistas import VistaDePyme

from . import servicio
from .models import Conversacion, MensajeDeConversacion

LIMITE_POR_HORA = 20


class SolicitudDeConversacion(serializers.Serializer[Any]):
    contexto_tipo = serializers.ChoiceField(choices=("alerta", "mantenimiento"))
    contexto_id = serializers.IntegerField(min_value=1)
    pregunta = serializers.CharField(max_length=500)


class MensajeSerializador(serializers.ModelSerializer[MensajeDeConversacion]):
    class Meta:
        model = MensajeDeConversacion
        fields = ["id", "rol", "contenido", "estado", "citas", "traza_id", "creado_en"]
        read_only_fields = fields


class ConversacionSerializador(serializers.ModelSerializer[Conversacion]):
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

    def get_queryset(self) -> QuerySet[Conversacion]:
        # Una Conversación es de su autor: ni otro usuario de la misma PYME la lee (ADR 0052).
        return super().get_queryset().filter(usuario=usuario_de(self.request)).order_by("-creado_en")

    def _autorizar_pregunta(self, request: Request) -> None:
        """Interruptor y cuota por usuario; la misma regla rige crear y continuar."""
        if not settings.CONVERSACION_HABILITADA:
            raise ServicioNoDisponible("La Conversación está deshabilitada.")

    def _consumir_cuota(self, request: Request) -> None:
        """Descuenta una pregunta con contador atómico; solo gasta la petición que se atiende (DT-98)."""
        clave = f"conversacion:{usuario_de(request).pk}"
        try:
            if cache.add(clave, 1, 3600):
                return
            usadas = cache.incr(clave)
        except ValueError:  # la clave expiró entre add e incr
            cache.add(clave, 1, 3600)
            return
        if usadas > LIMITE_POR_HORA:
            try:
                cache.decr(clave)  # la rechazada no gasta cupo
            except ValueError:
                pass
            raise Throttled(detail="Demasiadas preguntas. Inténtalo más tarde.")

    def list(self, request: Request) -> Response:
        return Response(self.get_serializer(self.get_queryset(), many=True).data)

    def retrieve(self, request: Request, pk: str | None = None) -> Response:
        conversacion = self.get_object()
        mensajes = MensajeDeConversacion.objects.de(pyme_del_usuario(request)).filter(conversacion=conversacion).order_by("creado_en")
        return Response(MensajeSerializador(mensajes, many=True).data)

    @extend_schema(request=SolicitudDeConversacion, responses={202: ConversacionSerializador},
                   summary="Enviar una pregunta al Asistente")
    def create(self, request: Request) -> Response:
        self._autorizar_pregunta(request)
        esquema = SolicitudDeConversacion(data=request.data)
        esquema.is_valid(raise_exception=True)
        datos = esquema.validated_data
        if not servicio.contexto_existe(pyme_del_usuario(request), datos["contexto_tipo"], datos["contexto_id"]):
            raise NotFound("Ese contexto no existe en tu PYME.")
        conversacion = (self.get_queryset().filter(
            contexto_tipo=datos["contexto_tipo"], contexto_id=datos["contexto_id"],
            estado=Conversacion.Estado.EN_PROCESO).first())
        if conversacion is None:
            conversacion = Conversacion.objects.create(
                pyme=pyme_del_usuario(request), usuario=usuario_de(request),
                contexto_tipo=datos["contexto_tipo"], contexto_id=datos["contexto_id"],
            )
        self._consumir_cuota(request)
        mensaje = servicio.enviar_mensaje(conversacion, datos["pregunta"])
        pregunta = datos["pregunta"]
        servicio.lanzar(lambda: servicio.procesar_mensaje(mensaje, pregunta))
        return Response({
            "id": conversacion.pk, "mensaje_id": mensaje.pk, "estado": mensaje.estado,
        }, status=status.HTTP_202_ACCEPTED)

    @action(detail=True, methods=["post"], url_path="mensajes")
    @extend_schema(request=SolicitudDeConversacion, responses={202: None}, summary="Continuar una conversación")
    def mensajes(self, request: Request, pk: str | None = None) -> Response:
        self._autorizar_pregunta(request)
        conversacion = self.get_object()
        esquema = SolicitudDeConversacion(data=request.data)
        esquema.is_valid(raise_exception=True)
        if (esquema.validated_data["contexto_tipo"] != conversacion.contexto_tipo
                or esquema.validated_data["contexto_id"] != conversacion.contexto_id):
            raise ValidationError("El contexto no coincide con esta conversación.")
        with transaction.atomic():
            # Bloqueo de la fila: dos mensajes a la vez no pueden pasar ambos el tope de 10 turnos (DT-98).
            conversacion = self.get_queryset().select_for_update().get(pk=conversacion.pk)
            turnos = MensajeDeConversacion.objects.de(pyme_del_usuario(request)).filter(
                conversacion=conversacion, rol="persona").count()
            if turnos >= 10:
                raise Throttled(detail="La conversación llegó a su límite de 10 turnos. Abre una nueva.")
            self._consumir_cuota(request)
            mensaje = servicio.enviar_mensaje(conversacion, esquema.validated_data["pregunta"])
        pregunta = esquema.validated_data["pregunta"]
        servicio.lanzar(lambda: servicio.procesar_mensaje(mensaje, pregunta))
        return Response({"id": conversacion.pk, "mensaje_id": mensaje.pk, "estado": mensaje.estado},
                        status=status.HTTP_202_ACCEPTED)
