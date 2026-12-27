"""API del panel operativo del Administrador (R-05). Sin datos de negocio de las PYMES."""
from datetime import timedelta

from django.db.models import Count
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from nucleo_comun.paginacion import PaginacionDelNucleo
from nucleo_comun.enmascarado import enmascarar as _enmascarar
from nucleo_comun.permisos import SoloAdministrador
from nucleo_comun.roles import Rol

from aplicaciones.alertas.models import Diagnostico
from aplicaciones.buzon.models import Recomendacion
from aplicaciones.cuentas.sesiones import cortar_sesiones
from aplicaciones.internos.autenticacion import PermisoDeServicio, TokenDeServicio
from aplicaciones.activos.models import Maquina
from aplicaciones.pymes.models import Pyme

from .models import EntradaDePlataforma, EventoDeComponente, RegistroDeSistema
from .serializadores import ClaveDeCuentaSerializador, EstadoDeCuentaSerializador, MaquinaSerializador, LicenciaSerializador, PymeSerializador, UsuarioSerializador
from .servicio import comprobar_componente, estado_de_la_aplicacion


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


class _VistaDelAdministrador(APIView):
    permission_classes = [IsAuthenticated, SoloAdministrador]


class ComponentesVista(_VistaDelAdministrador):
    @extend_schema(responses={200: None}, summary="Estado de los componentes de la plataforma")
    def get(self, request):
        estados = estado_de_la_aplicacion(request.headers.get("X-Request-ID", ""))
        for estado in estados:
            _registrar(estado)
        return Response({"componentes": estados})


class BitacoraVista(_VistaDelAdministrador):
    @extend_schema(responses={200: None}, summary="Bitácora de acciones del Administrador")
    def get(self, request):
        entradas = EntradaDePlataforma.objects.select_related("actor")[:50]
        return Response({"entradas": [{"accion": e.accion, "referencia": e.referencia,
                                       "actor": e.actor.nombre[:40], "creado": e.creado.isoformat()} for e in entradas]})


class EventosVista(_VistaDelAdministrador):
    @extend_schema(responses={200: None}, summary="Últimos eventos de los componentes")
    def get(self, request):
        consulta = EventoDeComponente.objects.all()
        componente = request.query_params.get("componente", "")
        if componente:
            consulta = consulta.filter(componente=componente[:40])
        try:
            limite = int(request.query_params.get("limite", 50))
        except ValueError:
            raise ValidationError("limite debe ser un entero.") from None
        if not 1 <= limite <= 50:
            raise ValidationError("limite debe estar entre 1 y 50.")
        return Response({"eventos": [{
            "componente": e.componente, "nivel": e.nivel, "mensaje": _enmascarar(e.mensaje),
            "solicitud": e.solicitud, "creado": e.creado.isoformat(),
        } for e in consulta[:limite]]})


class LogsVista(_VistaDelAdministrador):
    @extend_schema(responses={200: None}, summary="Logs técnicos del sistema (enmascarados)")
    def get(self, request):
        consulta = RegistroDeSistema.objects.all()
        nivel = request.query_params.get("nivel", "")
        if nivel:
            if nivel not in dict(RegistroDeSistema.Nivel.choices):
                raise ValidationError("Nivel inválido.")
            consulta = consulta.filter(nivel=nivel)
        componente = request.query_params.get("componente", "")[:40]
        if componente:
            consulta = consulta.filter(componente=componente)
        solicitud = request.query_params.get("solicitud", "")[:64]
        if solicitud:
            consulta = consulta.filter(solicitud=solicitud)
        texto = request.query_params.get("q", "")[:100]
        if texto:
            consulta = consulta.filter(Q(mensaje__icontains=texto) | Q(evento__icontains=texto))
        for nombre, campo in (("desde", "creado__gte"), ("hasta", "creado__lte")):
            valor = request.query_params.get(nombre)
            if not valor:
                continue
            fecha = parse_datetime(valor)
            if fecha is None:
                raise ValidationError(f"{nombre} debe ser una fecha ISO 8601.")
            if timezone.is_naive(fecha):
                fecha = timezone.make_aware(fecha)
            consulta = consulta.filter(**{campo: fecha})
        try:
            limite = int(request.query_params.get("limite", 50))
            offset = min(int(request.query_params.get("offset", 0)), 2**31)
        except ValueError:
            raise ValidationError("limite y offset deben ser enteros.") from None
        if not 1 <= limite <= 100 or offset < 0:
            raise ValidationError("limite debe estar entre 1 y 100 y offset no puede ser negativo.")
        total = consulta.count()
        return Response({"total": total, "limite": limite, "offset": offset, "logs": [{
            "id": r.pk, "nivel": r.nivel, "componente": r.componente, "evento": r.evento,
            "mensaje": _enmascarar(r.mensaje, 500), "solicitud": r.solicitud,
            "traza": r.traza_id, "creado": r.creado.isoformat(),
        } for r in consulta[offset:offset + limite]]})


class RegistrarLogsVista(APIView):
    """Ingreso interno de logs estructurados desde cuentas de servicio autorizadas."""

    authentication_classes = [TokenDeServicio]
    permission_classes = [PermisoDeServicio]
    cuentas_permitidas = {"SA-02", "SA-03"}
    alcance = "logs:escribir"

    @extend_schema(request=None, responses={201: None}, summary="Registrar logs técnicos (servicios)")
    def post(self, request):
        eventos = request.data.get("eventos")
        if not isinstance(eventos, list) or not 1 <= len(eventos) <= 50:
            raise ValidationError("Envía entre 1 y 50 eventos.")
        filas = []
        for evento in eventos:
            if not isinstance(evento, dict):
                raise ValidationError("Cada evento debe ser un objeto.")
            nivel = str(evento.get("nivel", "info"))
            componente = str(evento.get("componente", ""))[:40]
            mensaje = str(evento.get("mensaje", ""))
            if (nivel not in dict(RegistroDeSistema.Nivel.choices) or not componente
                    or not mensaje or len(mensaje) > 500):
                raise ValidationError("Evento inválido: nivel, componente y mensaje (máx. 500) son obligatorios.")
            filas.append(RegistroDeSistema(
                nivel=nivel, componente=componente, evento=str(evento.get("evento", ""))[:64],
                mensaje=_enmascarar(mensaje, 500), solicitud=str(evento.get("solicitud", ""))[:64],
                traza_id=str(evento.get("traza_id", ""))[:64]))
        RegistroDeSistema.objects.bulk_create(filas)
        return Response({"guardados": len(filas)}, status=201)


class ComprobarVista(_VistaDelAdministrador):
    @extend_schema(request=None, responses={200: None}, summary="Comprobar un componente (solo lectura)")
    def post(self, request):
        nombre = str(request.data.get("componente", ""))[:40]
        estado = comprobar_componente(nombre, request.headers.get("X-Request-ID", ""))
        _registrar(estado)
        return Response(estado)


class TrazasVista(_VistaDelAdministrador):
    @extend_schema(responses={200: None}, summary="Últimas ejecuciones del Asistente y conteo por estado")
    def get(self, request):
        # R-05 no pertenece a ninguna PYME: la lectura global es explícita y se registra abajo.
        diagnosticos = Diagnostico.objects.sin_filtro_de_pyme().order_by("-creado_en")[:20]
        items = [{
            "id": d.pk, "estado": d.estado, "traza": d.traza_id,
            "evidencias": d.evidencia_set.sin_filtro_de_pyme().count(),
            "creado": d.creado_en.isoformat(),
        } for d in diagnosticos]
        resumen = {estado: Diagnostico.objects.sin_filtro_de_pyme().filter(estado=estado).count()
                   for estado in ("completo", "incompleto", "sin_evidencia_suficiente")}
        EntradaDePlataforma.objects.create(actor=request.user, accion="consultar trazas", referencia="asistente")
        return Response({"trazas": items, "resumen": resumen})


class UsuariosVista(_VistaDelAdministrador):
    @extend_schema(responses={200: None}, summary="Listar usuarios de la plataforma (solo R-05)")
    def get(self, request):
        usuarios = get_user_model().objects.select_related("pyme").order_by("email")
        EntradaDePlataforma.objects.create(actor=request.user, accion="listar usuarios", referencia="usuarios")
        paginador = PaginacionDelNucleo()
        pagina = paginador.paginate_queryset(usuarios, request, view=self)
        return paginador.get_paginated_response([{
            "id": u.pk, "propia": u.pk == request.user.pk, "correo": u.email, "rol": u.rol, "pyme": u.pyme.nombre if u.pyme else None,
            "activo": u.is_active, "ultimo_acceso": u.last_login.isoformat() if u.last_login else None,
        } for u in pagina])


class BuzonVista(_VistaDelAdministrador):
    @extend_schema(responses={200: None}, summary="Buzón de recomendaciones de todas las PYMES (solo R-05)")
    def get(self, request):
        # ADR 0064: la única lectura de R-05 que cruza PYMES con texto escrito por sus personas.
        recomendaciones = Recomendacion.objects.sin_filtro_de_pyme().select_related("pyme")
        EntradaDePlataforma.objects.create(actor=request.user, accion="consultar buzón", referencia="buzon")
        paginador = PaginacionDelNucleo()
        pagina = paginador.paginate_queryset(recomendaciones, request, view=self)
        return paginador.get_paginated_response([{
            "id": r.pk, "texto": r.texto, "pyme": r.pyme.nombre, "rol": r.rol, "creado": r.creado.isoformat(),
        } for r in pagina])


class _AltaVista(_VistaDelAdministrador):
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

    @extend_schema(responses={200: None}, summary="PYMES para elegir al dar de alta usuarios y máquinas (solo R-05)")
    def get(self, request):
        paginador = PaginacionDelNucleo()
        pagina = paginador.paginate_queryset(Pyme.objects.order_by("nombre"), request, view=self)
        # Solo el número de Máquinas, para decidir la licencia: ningún dato de negocio de la PYME.
        usadas = dict(Maquina.objects.sin_filtro_de_pyme().filter(pyme__in=pagina)
                      .values_list("pyme").annotate(n=Count("pk")))
        return paginador.get_paginated_response([{
            "id": p.pk, "nombre": p.nombre, "maquinas": usadas.get(p.pk, 0),
            "limite_maquinas": p.limite_maquinas, "licencia_vence": p.licencia_vence,
        } for p in pagina])


class LicenciaVista(_VistaDelAdministrador):
    """DT-143 (RF-36): el Administrador amplía el límite de Máquinas de una PYME o le pone vencimiento."""

    @extend_schema(request=LicenciaSerializador, responses={200: None}, summary="Cambiar la licencia de una PYME (solo R-05)")
    def post(self, request, pk: int):
        esquema = LicenciaSerializador(data=request.data)
        esquema.is_valid(raise_exception=True)
        datos = esquema.validated_data
        with transaction.atomic():
            pyme = get_object_or_404(Pyme.objects.select_for_update(), pk=pk)
            pyme.limite_maquinas, pyme.licencia_vence = datos["limite_maquinas"], datos["vence"]
            pyme.save(update_fields=["limite_maquinas", "licencia_vence"])
            EntradaDePlataforma.objects.create(actor=request.user, accion="cambiar licencia", referencia=f"pyme:{pyme.pk}")
        return Response({"limite_maquinas": pyme.limite_maquinas, "licencia_vence": pyme.licencia_vence})


class UsuarioVista(_AltaVista):
    serializador = UsuarioSerializador
    accion = "crear usuario"

    def get(self, request):
        """Mismo listado que UsuariosVista: GET consulta, POST da de alta."""
        return UsuariosVista().get(request)


def _cuenta_ajena(actor_id: int, pk: int):
    """La cuenta `pk`, bloqueada para escribir, si quien actúa sigue activo y no es ella misma. Bloquear antes a todos los
    Administradores serializa dos desactivaciones cruzadas: siempre queda al menos uno. Va dentro de una transacción."""
    usuarios = get_user_model().objects.select_for_update()
    administradores = {u.pk: u for u in usuarios.filter(rol=Rol.ADMINISTRADOR).order_by("pk")}
    if not administradores[actor_id].is_active:
        raise PermissionDenied("Tu cuenta ya no está activa.")
    if pk == actor_id:
        raise ValidationError("No puedes hacer este cambio en tu propia cuenta.")
    return get_object_or_404(usuarios, pk=pk)


class EstadoDeUsuarioVista(_VistaDelAdministrador):
    @extend_schema(request=EstadoDeCuentaSerializador, responses={200: None}, summary="Desactivar o reactivar una cuenta (solo R-05)")
    def post(self, request, pk: int):
        esquema = EstadoDeCuentaSerializador(data=request.data)
        esquema.is_valid(raise_exception=True)
        activo = esquema.validated_data["activo"]
        with transaction.atomic():
            cuenta = _cuenta_ajena(request.user.pk, pk)
            if cuenta.is_active != activo:
                cuenta.is_active = activo
                cuenta.save(update_fields=["is_active"])
                if not activo:
                    cortar_sesiones(cuenta)
                EntradaDePlataforma.objects.create(
                    actor=request.user, accion="reactivar usuario" if activo else "desactivar usuario",
                    referencia=f"usuario:{cuenta.pk}")
        return Response({"id": cuenta.pk, "activo": activo})


class ClaveDeUsuarioVista(_VistaDelAdministrador):
    @extend_schema(request=ClaveDeCuentaSerializador, responses={200: None}, summary="Restablecer la contraseña de una cuenta (solo R-05)")
    def post(self, request, pk: int):
        with transaction.atomic():
            cuenta = _cuenta_ajena(request.user.pk, pk)
            esquema = ClaveDeCuentaSerializador(data=request.data, context={"cuenta": cuenta})
            esquema.is_valid(raise_exception=True)
            cuenta.set_password(esquema.validated_data["password"])
            cuenta.save(update_fields=["password"])
            cortar_sesiones(cuenta)
            EntradaDePlataforma.objects.create(actor=request.user, accion="restablecer contraseña", referencia=f"usuario:{cuenta.pk}")
        return Response({"id": cuenta.pk})


class MaquinaVista(_AltaVista):
    serializador = MaquinaSerializador
    accion = "crear máquina"
