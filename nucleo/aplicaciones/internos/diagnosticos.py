"""Costura del Diagnóstico persistido por C-04 (ADR 0043): alertas internas, outbox (reclamar, progreso, liberar) y resultado.

La PYME sale siempre del token firmado (D-07).
"""
import uuid
from typing import Any, cast
from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from django.db.models import Q, QuerySet
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.exceptions import APIException, PermissionDenied
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from aplicaciones.activos.models import Maquina
from aplicaciones.alertas.models import Alerta, Diagnostico, Evidencia, EstadoDiagnostico, TipoEvidencia
from aplicaciones.alertas.evidencia import referencias_verificables
from aplicaciones.alertas.serializadores import AlertaInternaSerializador
from aplicaciones.notificaciones.models import Notificacion

from nucleo_comun.errores import cuerpo_de

from .autenticacion import CuentaDeServicio, PermisoDeServicio, TokenDeServicio
from .comun import SolicitudInvalida, pyme_de


INTENTOS_MAXIMOS = 3  # outbox (ADR 0048): agotados, el Diagnóstico queda Incompleto


def cerrar_como_incompleto(diagnostico: Diagnostico) -> None:
    diagnostico.estado = EstadoDiagnostico.INCOMPLETO
    diagnostico.bloqueado_hasta = None
    diagnostico.lease = ""
    diagnostico.save(update_fields=["estado", "bloqueado_hasta", "lease"])


def base_de_diagnosticos(request: Request) -> QuerySet[Diagnostico]:
    """Outbox: el alcance explícito de plataforma ve todas las PYMES; sin él, solo la del token (DT-104).

    `pyme=0` por sí solo no levanta el filtro: un token sin el claim de alcance es un error de
    configuración y se rechaza con 403 en vez de devolver silenciosamente «sin pendientes».
    """
    if pyme_de(request) == 0:
        if not cast(CuentaDeServicio, request.user).plataforma:
            raise PermissionDenied("pyme=0 requiere el alcance explícito de plataforma.")
        return Diagnostico.objects.sin_filtro_de_pyme().filter(pyme__aislada_desde__isnull=True)   # DT-42
    return Diagnostico.objects.de(pyme_de(request))


class AlertaInternaVista(APIView):
    """`POST /api/interno/v1/alertas/`: C-05 (SA-03) crea una Alerta cuando el riesgo supera el Umbral."""

    authentication_classes = [TokenDeServicio]
    permission_classes = [PermisoDeServicio]
    cuentas_permitidas = {"SA-03"}
    alcance = "alertas:crear"

    @extend_schema(request=AlertaInternaSerializador, responses={201: None, 422: None, 404: None},
                   summary="Crear una Alerta (solo SA-03)")
    def post(self, request: Request) -> Response:
        esquema = AlertaInternaSerializador(data=request.data)
        if not esquema.is_valid():
            raise SolicitudInvalida()
        datos = esquema.validated_data

        maquina = get_object_or_404(Maquina.objects.de(pyme_de(request)), pk=datos["maquina_id"])
        puntaje = Decimal(str(datos["puntaje"]))
        if puntaje <= maquina.umbral:
            raise SolicitudInvalida("El puntaje no supera el umbral de la máquina.")

        # Alerta y Notificación son una sola escritura lógica: si una falla, no queda la otra.
        with transaction.atomic():
            alerta = Alerta.objects.create(
                pyme=maquina.pyme, maquina=maquina, puntaje=puntaje, umbral=maquina.umbral,
            )
            # ADR 0048: el Diagnóstico nace En proceso con la Alerta. P-10 tiene un estado real
            # desde el primer momento y no tiene que inferirlo de un objeto ausente.
            Diagnostico.objects.create(
                pyme=maquina.pyme, alerta=alerta, estado=EstadoDiagnostico.EN_PROCESO,
                etapa="leyendo_datos", traza_id="",
            )
            # Título y cuerpo deterministas: solo datos de la Máquina de la PYME del token, nunca ajenos.
            Notificacion.objects.create(
                pyme=maquina.pyme, tipo=Notificacion.Tipo.ALERTA,
                titulo=f"Alerta en {maquina.nombre}",
                cuerpo=f"La máquina {maquina.nombre} superó su umbral de riesgo.",
                referencia_id=f"alerta:{alerta.pk}",
            )
        return Response({"id": alerta.pk}, status=status.HTTP_201_CREATED)


class ConflictoDeDiagnostico(APIException):
    """409: el Diagnóstico ya tiene resultado; el progreso no puede hacerlo retroceder."""

    status_code = 409
    default_detail = "El Diagnóstico ya tiene un resultado."
    default_code = "diagnostico_finalizado"


class ProgresoDelDiagnosticoSerializador(serializers.Serializer[Any]):
    alerta_id = serializers.IntegerField(min_value=1)
    maquina_id = serializers.IntegerField(min_value=1)
    traza_id = serializers.CharField(max_length=64)
    etapa = serializers.ChoiceField(choices=("leyendo_datos", "redactando", "persistiendo"))


class ProgresoDelDiagnosticoVista(APIView):
    """F1: C-04 informa de etapas reales; nunca decide el estado final (ADR 0048)."""

    authentication_classes = [TokenDeServicio]
    permission_classes = [PermisoDeServicio]
    cuentas_permitidas = {"SA-02"}
    alcance = "diagnosticos:crear"

    @extend_schema(request=ProgresoDelDiagnosticoSerializador,
                   responses={200: None, 404: None, 409: None, 422: None},
                   summary="Informar de la etapa del Diagnóstico En proceso")
    def post(self, request: Request) -> Response:
        esquema = ProgresoDelDiagnosticoSerializador(data=request.data)
        if not esquema.is_valid():
            raise SolicitudInvalida()
        datos = esquema.validated_data
        pyme_id = pyme_de(request)
        alerta = get_object_or_404(Alerta.objects.de(pyme_id), pk=datos["alerta_id"])
        if alerta.maquina_id != datos["maquina_id"]:
            raise SolicitudInvalida("La Alerta no pertenece a esa Máquina.")
        diagnostico = get_object_or_404(Diagnostico.objects.de(pyme_id), alerta=alerta)
        if diagnostico.estado != EstadoDiagnostico.EN_PROCESO:
            raise ConflictoDeDiagnostico()
        if diagnostico.traza_id and diagnostico.traza_id != datos["traza_id"]:
            raise SolicitudInvalida("La traza no coincide con el Diagnóstico En proceso.")

        diagnostico.etapa = datos["etapa"]
        diagnostico.traza_id = datos["traza_id"]
        diagnostico.save(update_fields=["etapa", "traza_id"])
        return Response({"id": diagnostico.pk, "estado": diagnostico.estado, "etapa": diagnostico.etapa})


class ReclamarDiagnosticoVista(APIView):
    """Ola 5 / ADR 0048 enmendada: C-04 reclama una fila durable En proceso con un lease.

    `SKIP LOCKED` evita que dos workers ejecuten el mismo diagnóstico; la PYME sale del token.
    """

    authentication_classes = [TokenDeServicio]
    permission_classes = [PermisoDeServicio]
    cuentas_permitidas = {"SA-02"}
    alcance = "diagnosticos:crear"
    LEASE = timedelta(seconds=90)

    @extend_schema(responses={200: None}, summary="Reclamar un Diagnóstico pendiente (outbox)")
    def post(self, request: Request) -> Response:
        ahora = timezone.now()
        # SA-02 con `pyme=0` es el worker del outbox: reclama de cualquier PYME. El token de
        # escritura del resultado sigue llevando la PYME real (ADR 0048 enmendada).
        base = base_de_diagnosticos(request)
        with transaction.atomic():
            libres = (base
                      .select_for_update(skip_locked=True)
                      .filter(estado=EstadoDiagnostico.EN_PROCESO, disponible_en__lte=ahora)
                      .filter(Q(bloqueado_hasta__isnull=True) | Q(bloqueado_hasta__lt=ahora))
                      .order_by("creado_en"))
            # DT-123: un worker que murió o no pudo liberar deja filas agotadas; se cierran aquí, no se reentregan.
            while (diagnostico := libres.first()) is not None and diagnostico.intentos >= INTENTOS_MAXIMOS:
                cerrar_como_incompleto(diagnostico)
            if diagnostico is None:
                return Response({"pendiente": False})
            lease = uuid.uuid4().hex
            diagnostico.bloqueado_hasta = ahora + self.LEASE
            diagnostico.intentos += 1
            diagnostico.lease = lease
            diagnostico.save(update_fields=["bloqueado_hasta", "intentos", "lease"])
        return Response({
            "pendiente": True,
            "diagnostico_id": diagnostico.pk,
            "alerta_id": diagnostico.alerta_id,
            "maquina_id": diagnostico.alerta.maquina_id,
            # La PYME es la de la fila reclamada, no la del token: el worker de plataforma
            # firma con pyme=0 y construiría el contexto del diagnóstico con PYME 0 (DT-88).
            "pyme_id": diagnostico.pyme_id,
            "traza_id": diagnostico.traza_id,
            "intento": diagnostico.intentos,
            "lease": lease,
        })


class LiberarDiagnosticoVista(APIView):
    """Devuelve la fila al outbox si el worker falló, o la cierra como Incompleta tras 3 intentos."""

    authentication_classes = [TokenDeServicio]
    permission_classes = [PermisoDeServicio]
    cuentas_permitidas = {"SA-02"}
    alcance = "diagnosticos:crear"

    @extend_schema(responses={200: None, 404: None, 409: None, 422: None},
                   summary="Liberar un Diagnóstico reclamado (outbox)")
    def post(self, request: Request) -> Response:
        datos = cuerpo_de(request)
        try:
            diagnostico_id = int(datos.get("diagnostico_id", 0))
        except (TypeError, ValueError):
            raise SolicitudInvalida() from None
        lease = str(datos.get("lease") or "")
        base = base_de_diagnosticos(request)
        with transaction.atomic():
            diagnostico = get_object_or_404(base.select_for_update(), pk=diagnostico_id)
            ahora = timezone.now()
            # Solo el worker que recibió este lease puede liberar: otro worker pudo reclamar la fila (DT-89).
            if not lease or diagnostico.lease != lease or diagnostico.estado != EstadoDiagnostico.EN_PROCESO \
                    or diagnostico.bloqueado_hasta is None or diagnostico.bloqueado_hasta <= ahora:
                raise ConflictoDeDiagnostico()
            if diagnostico.intentos >= INTENTOS_MAXIMOS:
                cerrar_como_incompleto(diagnostico)
                return Response({"estado": diagnostico.estado, "reintentar": False})
            diagnostico.bloqueado_hasta = None
            diagnostico.lease = ""
            diagnostico.disponible_en = ahora + timedelta(seconds=30 * diagnostico.intentos)
            diagnostico.save(update_fields=["bloqueado_hasta", "lease", "disponible_en"])
        return Response({"estado": diagnostico.estado, "reintentar": True})


class EvidenciaInternaSerializador(serializers.Serializer[Any]):
    referencia = serializers.CharField(max_length=64)
    tipo = serializers.ChoiceField(choices=TipoEvidencia.choices)
    resumen = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")
    fecha = serializers.CharField(max_length=32, required=False, allow_blank=True, default="")
    fuente = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    pagina = serializers.IntegerField(min_value=0, required=False, allow_null=True, default=None)


class DiagnosticoInternoSerializador(serializers.Serializer[Any]):
    alerta_id = serializers.IntegerField(min_value=1)
    maquina_id = serializers.IntegerField(min_value=1)
    estado = serializers.ChoiceField(choices=EstadoDiagnostico.choices)
    causa_probable = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")
    traza_id = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")
    duracion_ms = serializers.IntegerField(min_value=0, required=False, default=0)
    evidencia = serializers.ListField(child=EvidenciaInternaSerializador(), required=False, default=[])


class DiagnosticoInternoVista(APIView):
    """C-04 persiste su resultado en C-03 (Matriz §6.2). Nunca aprueba ni envía nada (LLM06:2025)."""

    authentication_classes = [TokenDeServicio]
    permission_classes = [PermisoDeServicio]
    cuentas_permitidas = {"SA-02"}
    alcance = "diagnosticos:crear"

    @extend_schema(request=DiagnosticoInternoSerializador, responses={201: None, 200: None, 404: None, 422: None},
                   summary="Persistir el Diagnóstico del Asistente de IA")
    def post(self, request: Request) -> Response:
        esquema = DiagnosticoInternoSerializador(data=request.data)
        if not esquema.is_valid():
            raise SolicitudInvalida()
        datos = esquema.validated_data
        pyme_id = pyme_de(request)
        alerta = get_object_or_404(Alerta.objects.de(pyme_id), pk=datos["alerta_id"])
        if alerta.maquina_id != datos["maquina_id"]:
            raise SolicitudInvalida("La Alerta no pertenece a esa Máquina.")
        if not referencias_verificables(pyme_id, alerta.maquina_id, datos["evidencia"]):
            raise SolicitudInvalida("Hay evidencia citada que no se puede verificar para esa PYME y Máquina.")

        with transaction.atomic():
            diagnostico, creado = Diagnostico.objects.de(pyme_id).get_or_create(
                alerta=alerta,
                defaults={
                    "pyme_id": pyme_id,
                    "estado": datos["estado"],
                    "causa_probable": datos["causa_probable"],
                    "traza_id": datos["traza_id"],
                    "duracion_ms": datos["duracion_ms"],
                },
            )
            if not creado:
                if diagnostico.estado != EstadoDiagnostico.EN_PROCESO:
                    # ADR 0043: el primer resultado final gana; un reintento no lo sobrescribe.
                    return Response({"id": diagnostico.pk}, status=status.HTTP_200_OK)
                # ADR 0048: el placeholder En proceso se convierte en resultado final.
                diagnostico.estado = datos["estado"]
                diagnostico.causa_probable = datos["causa_probable"]
                diagnostico.traza_id = datos["traza_id"] or diagnostico.traza_id
                diagnostico.duracion_ms = datos["duracion_ms"]
                diagnostico.etapa = ""
                diagnostico.save(update_fields=["estado", "causa_probable", "traza_id", "duracion_ms", "etapa"])
                creado = True  # el resultado pasa a estar disponible: 201 para quien esperaba el placeholder
            # DT-115: `svc_django` no tiene DELETE (DT-97). El placeholder no lleva evidencia, y si la llevara no se duplica.
            ya_citadas = set(Evidencia.objects.de(pyme_id).filter(diagnostico=diagnostico).values_list("referencia", flat=True))
            for cita in datos["evidencia"]:
                if cita["referencia"] in ya_citadas:
                    continue
                ya_citadas.add(cita["referencia"])
                Evidencia.objects.de(pyme_id).create(
                    pyme_id=pyme_id, diagnostico=diagnostico, tipo=cita["tipo"],
                    referencia=cita["referencia"], resumen=cita.get("resumen", ""), fecha=cita.get("fecha", ""),
                    fuente=cita.get("fuente", ""), pagina=cita.get("pagina"),
                )
        return Response({"id": diagnostico.pk}, status=status.HTTP_201_CREATED if creado else status.HTTP_200_OK)
