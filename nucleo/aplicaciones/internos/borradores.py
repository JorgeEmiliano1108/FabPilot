"""Costura de escritura de Borradores desde C-04 (ADR 0029).
"""

from django.db import transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import APIView

from aplicaciones.alertas.models import Alerta
from aplicaciones.bitacora.models import Entrada
from aplicaciones.componentes.models import Repuesto
from aplicaciones.ordenes.models import Borrador
from aplicaciones.pymes.models import Pyme

from .autenticacion import PermisoDeServicio, TokenDeServicio
from .comun import SolicitudInvalida, pyme_de


class CrearBorradorSerializador(serializers.Serializer):
    alerta_id = serializers.IntegerField(min_value=1)
    repuesto_id = serializers.IntegerField(min_value=1)
    cantidad = serializers.IntegerField(min_value=1, max_value=100)
    traza_id = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")


class CrearBorradorVista(APIView):
    """T-05 para AG-04: crea un Borrador. Nunca aprueba, edita ni envía una orden (LLM06:2025)."""

    authentication_classes = [TokenDeServicio]
    permission_classes = [PermisoDeServicio]
    cuentas_permitidas = {"SA-02"}
    alcance = "borradores:crear"

    @extend_schema(request=CrearBorradorSerializador, responses={201: None, 409: None, 422: None, 404: None},
                   summary="Crear un Borrador de orden (T-05)")
    def post(self, request):
        esquema = CrearBorradorSerializador(data=request.data)
        if not esquema.is_valid():
            raise SolicitudInvalida()
        datos = esquema.validated_data
        pyme_id = pyme_de(request)

        alerta = get_object_or_404(Alerta.objects.de(pyme_id), pk=datos["alerta_id"])
        repuesto = get_object_or_404(Repuesto.objects.de(pyme_id).filter(activo=True), pk=datos["repuesto_id"])
        monto = repuesto.precio * datos["cantidad"]
        pyme = get_object_or_404(Pyme, pk=pyme_id)
        if monto > pyme.limite_monto:
            raise SolicitudInvalida("El monto supera el límite de la PYME; no se creó el borrador.")

        with transaction.atomic():
            if Borrador.objects.de(pyme_id).filter(alerta=alerta).exists():
                raise ConflictoDeBorrador()
            borrador = Borrador.objects.create(
                pyme=pyme, maquina=alerta.maquina, alerta=alerta, repuesto=repuesto,
                descripcion=repuesto.nombre[:200], cantidad=datos["cantidad"], monto=monto,
                creado_por_tipo="cuenta_de_servicio", creado_por="SA-02",
            )
            Entrada.objects.create(
                pyme=pyme, actor_tipo=Entrada.ActorTipo.AGENTE, cuenta_servicio="SA-02",
                tipo=Entrada.Tipo.AGENTE,
                accion="crear borrador", traza_id=datos["traza_id"], referencia=f"borrador:{borrador.pk}",
            )
        return Response({"id": borrador.pk}, status=status.HTTP_201_CREATED)


class ConflictoDeBorrador(APIException):
    status_code = 409
    default_detail = "Esa Alerta ya originó un Borrador."
    default_code = "borrador_duplicado"
