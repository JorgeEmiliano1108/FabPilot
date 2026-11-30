"""API del panel operativo del Vigilante (R-05). Sin datos de negocio de las PYMES."""
from django.db import transaction
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from nucleo_comun.permisos import SoloVigilante

from .models import EntradaDePlataforma
from .serializadores import MaquinaSerializador, PymeSerializador, UsuarioSerializador
from .servicio import estado_de_la_aplicacion


class _VistaDelVigilante(APIView):
    permission_classes = [IsAuthenticated, SoloVigilante]


class ComponentesVista(_VistaDelVigilante):
    @extend_schema(responses={200: None}, summary="Estado de los componentes de la plataforma")
    def get(self, request):
        return Response({"componentes": estado_de_la_aplicacion()})


class BitacoraVista(_VistaDelVigilante):
    @extend_schema(responses={200: None}, summary="Bitácora de acciones del Vigilante")
    def get(self, request):
        entradas = EntradaDePlataforma.objects.select_related("actor")[:50]
        return Response({"entradas": [{"accion": e.accion, "referencia": e.referencia,
                                       "actor": e.actor.nombre[:40], "creado": e.creado.isoformat()} for e in entradas]})


class _AltaVista(_VistaDelVigilante):
    serializador = None
    accion = ""

    def post(self, request):
        esquema = self.serializador(data=request.data)
        esquema.is_valid(raise_exception=True)
        with transaction.atomic():
            objeto = esquema.save()
            EntradaDePlataforma.objects.create(
                actor=request.user, accion=self.accion, referencia=f"{type(objeto).__name__.lower()}:{objeto.pk}",
            )
        return Response({"id": objeto.pk}, status=201)


class PymeVista(_AltaVista):
    serializador = PymeSerializador
    accion = "crear pyme"


class UsuarioVista(_AltaVista):
    serializador = UsuarioSerializador
    accion = "crear usuario"


class MaquinaVista(_AltaVista):
    serializador = MaquinaSerializador
    accion = "crear máquina"
