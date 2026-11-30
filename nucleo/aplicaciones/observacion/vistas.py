"""API del panel operativo del Vigilante (R-05). Sin datos de negocio de las PYMES."""
import re
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from nucleo_comun.permisos import SoloVigilante

from aplicaciones.alertas.models import Diagnostico

from .models import EntradaDePlataforma, EventoDeComponente
from .serializadores import MaquinaSerializador, PymeSerializador, UsuarioSerializador
from .servicio import comprobar_componente, estado_de_la_aplicacion

CORREO = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
RUTA_INTERNA = re.compile(r"/(?:api|v1|run|venvs)/[^\s]+")
SECRETO = re.compile(r"\b[A-Za-z0-9_-]{32,}\b")


def _enmascarar(texto: str) -> str:
    texto = CORREO.sub("[correo]", texto)
    texto = RUTA_INTERNA.sub("[ruta]", texto)
    return SECRETO.sub("[dato]", texto)[:200]


def _registrar(estado: dict) -> None:
    """Un evento por componente como máximo cada 60 s: no llenar la BD con cada lectura del panel."""
    reciente = EventoDeComponente.objects.filter(
        componente=estado["nombre"], creado__gte=timezone.now() - timedelta(seconds=60)).exists()
    if reciente:
        return
    EventoDeComponente.objects.create(
        componente=estado["nombre"],
        nivel="info" if estado["estado"] == "operativo" else "aviso",
        mensaje=_enmascarar(f'{estado["estado"]}: {estado["detalle"]}'),
        solicitud=estado.get("solicitud", ""),
    )


class _VistaDelVigilante(APIView):
    permission_classes = [IsAuthenticated, SoloVigilante]


class ComponentesVista(_VistaDelVigilante):
    @extend_schema(responses={200: None}, summary="Estado de los componentes de la plataforma")
    def get(self, request):
        estados = estado_de_la_aplicacion(request.headers.get("X-Request-ID", ""))
        for estado in estados:
            _registrar(estado)
        return Response({"componentes": estados})


class BitacoraVista(_VistaDelVigilante):
    @extend_schema(responses={200: None}, summary="Bitácora de acciones del Vigilante")
    def get(self, request):
        entradas = EntradaDePlataforma.objects.select_related("actor")[:50]
        return Response({"entradas": [{"accion": e.accion, "referencia": e.referencia,
                                       "actor": e.actor.nombre[:40], "creado": e.creado.isoformat()} for e in entradas]})


class EventosVista(_VistaDelVigilante):
    @extend_schema(responses={200: None}, summary="Últimos eventos de los componentes")
    def get(self, request):
        consulta = EventoDeComponente.objects.all()
        componente = request.query_params.get("componente", "")
        if componente:
            consulta = consulta.filter(componente=componente[:40])
        limite = min(int(request.query_params.get("limite", 50)), 50)
        return Response({"eventos": [{
            "componente": e.componente, "nivel": e.nivel, "mensaje": _enmascarar(e.mensaje),
            "solicitud": e.solicitud, "creado": e.creado.isoformat(),
        } for e in consulta[:limite]]})


class ComprobarVista(_VistaDelVigilante):
    @extend_schema(request=None, responses={200: None}, summary="Comprobar un componente (solo lectura)")
    def post(self, request):
        nombre = str(request.data.get("componente", ""))[:40]
        estado = comprobar_componente(nombre, request.headers.get("X-Request-ID", ""))
        _registrar(estado)
        return Response(estado)


class TrazasVista(_VistaDelVigilante):
    @extend_schema(responses={200: None}, summary="Últimas ejecuciones del Asistente y conteo por estado")
    def get(self, request):
        # R-05 no pertenece a ninguna PYME: la lectura global es explícita y se registra abajo.
        diagnosticos = Diagnostico.objects.sin_filtro_de_pyme().order_by("-creado_en")[:20]
        items = [{
            "id": d.pk, "estado": d.estado, "traza": d.traza_id,
            "causa": _enmascarar(d.causa_probable or ""), "evidencias": d.evidencia_set.sin_filtro_de_pyme().count(),
            "creado": d.creado_en.isoformat(),
        } for d in diagnosticos]
        resumen = {estado: Diagnostico.objects.sin_filtro_de_pyme().filter(estado=estado).count()
                   for estado in ("completo", "incompleto", "sin_evidencia_suficiente")}
        EntradaDePlataforma.objects.create(actor=request.user, accion="consultar trazas", referencia="asistente")
        return Response({"trazas": items, "resumen": resumen})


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
