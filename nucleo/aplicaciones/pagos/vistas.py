"""S8/S9 · API del Pago de prueba y webhook con firma verificada."""
import json
from typing import Any

from django.conf import settings
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.exceptions import ParseError
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from aplicaciones.cuentas.autenticado import pyme_del_usuario, usuario_de
from nucleo_comun.entorno import leer
from nucleo_comun.errores import Conflicto, ServicioNoDisponible
from nucleo_comun.permisos import RolPermitido
from nucleo_comun.roles import Rol

from . import cliente, servicio


class PagoSerializador(serializers.Serializer[Any]):
    pago_id = serializers.IntegerField()
    checkout_url = serializers.URLField()
    estado = serializers.CharField()
    modo = serializers.CharField()
    importe_centavos = serializers.IntegerField()


class PagoVista(APIView):
    permission_classes = [RolPermitido]
    action = "create"
    roles_por_accion = {"create": {Rol.TECNICO}}

    @extend_schema(request=None, responses={201: PagoSerializador, 409: None, 503: None},
                   summary="Preparar pago de prueba")
    def post(self, request: Request, borrador_id: int) -> Response:
        if not settings.STRIPE_SANDBOX_HABILITADO:
            raise ServicioNoDisponible("El pago de prueba está deshabilitado.")
        Borrador = servicio.modelo("ordenes.Borrador")
        borrador = get_object_or_404(Borrador.objects.de(pyme_del_usuario(request)), pk=borrador_id)
        try:
            pago, creado = servicio.crear_pago(borrador, usuario_de(request))
        except ValueError as exc:
            raise Conflicto(str(exc)) from None
        except RuntimeError:
            raise ServicioNoDisponible from None
        datos = {"pago_id": pago.pk, "checkout_url": pago.checkout_url, "estado": pago.estado,
                 "modo": "prueba", "importe_centavos": pago.importe_centavos}
        return Response(datos, status=status.HTTP_201_CREATED if creado else status.HTTP_200_OK)


class EstadoDePagoVista(APIView):
    permission_classes = [RolPermitido]
    action = "retrieve"
    roles_por_accion = {"retrieve": {Rol.TECNICO}}

    @extend_schema(responses={200: None}, summary="Estado del Pago de prueba")
    def get(self, request: Request, pago_id: int) -> Response:
        Pago = servicio.modelo("pagos.PagoDePrueba")
        pago = get_object_or_404(Pago.objects.de(pyme_del_usuario(request)), pk=pago_id)
        return Response({"pago_id": pago.pk, "estado": pago.estado, "importe_centavos": pago.importe_centavos,
                         "moneda": pago.moneda, "checkout_url": pago.checkout_url})


class WebhookVista(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request: Request) -> Response:
        firma = request.META.get("HTTP_STRIPE_SIGNATURE", "")
        if not cliente.verificar_firma(firma, request.body, leer("STRIPE_SECRETO_WEBHOOK", "")):
            raise ParseError("Firma inválida.")
        try:
            evento = json.loads(request.body)
        except (ValueError, TypeError):
            raise ParseError("Cuerpo inválido.") from None
        try:
            resultado = servicio.procesar_evento(evento)
        except servicio.EventoInvalido:
            raise ParseError("Evento inválido.") from None
        except servicio.EventoNoAplicable:
            raise ServicioNoDisponible("El pago aún no está disponible; reintenta.") from None
        return Response({"recibido": resultado}, status=200)
