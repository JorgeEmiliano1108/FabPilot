"""API del panel operativo del Vigilante (R-05). Sin datos de negocio de las PYMES."""
from django.contrib.auth import get_user_model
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


class UsuariosVista(_VistaDelVigilante):
    @extend_schema(responses={200: None}, summary="Listar usuarios de la plataforma (solo R-05)")
    def get(self, request):
        usuarios = get_user_model().objects.select_related("pyme").order_by("email")
        EntradaDePlataforma.objects.create(actor=request.user, accion="listar usuarios", referencia="usuarios")
        return Response({"usuarios": [{
            "correo": u.email, "rol": u.rol, "pyme": u.pyme.nombre if u.pyme else None,
            "activo": u.is_active, "creado": u.last_login.isoformat() if u.last_login else "",
        } for u in usuarios]})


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

    def get(self, request):
        """Mismo listado que UsuariosVista: GET consulta, POST da de alta."""
        return UsuariosVista().get(request)


class MaquinaVista(_AltaVista):
    serializador = MaquinaSerializador
    accion = "crear máquina"
