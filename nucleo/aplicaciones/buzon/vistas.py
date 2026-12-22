"""RF-35: envío al Buzón. La lectura es del administrador de la aplicación y vive en `observacion` (ADR 0064)."""
from typing import Any

from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from aplicaciones.cuentas.autenticado import pyme_del_usuario, usuario_de
from nucleo_comun.enmascarado import TELEFONO, enmascarar
from nucleo_comun.permisos import RolPermitido
from nucleo_comun.roles import Rol

from .models import LARGO_MAXIMO, Recomendacion


class SolicitudDeRecomendacion(serializers.Serializer[Any]):
    texto = serializers.CharField(max_length=LARGO_MAXIMO)


class RecomendacionVista(APIView):
    permission_classes = [RolPermitido]
    action = "create"
    roles_por_accion = {"create": {Rol.ADMIN, Rol.TECNICO}}
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "recomendacion"

    @extend_schema(request=SolicitudDeRecomendacion, responses={201: None},
                   summary="Enviar una recomendación sobre la app")
    def post(self, request: Request) -> Response:
        esquema = SolicitudDeRecomendacion(data=request.data)
        esquema.is_valid(raise_exception=True)
        usuario = usuario_de(request)
        # Sin correos, teléfonos ni secretos (RNF-06): quien lee es de fuera de la PYME.
        # Los secretos primero: el patrón de teléfono mordería sus dígitos y dejarían de reconocerse.
        texto = TELEFONO.sub("[teléfono]", enmascarar(esquema.validated_data["texto"], LARGO_MAXIMO))[:LARGO_MAXIMO]
        fila = Recomendacion.objects.create(pyme=pyme_del_usuario(request), usuario=usuario, rol=usuario.rol, texto=texto)
        return Response({"id": fila.pk}, status=status.HTTP_201_CREATED)
