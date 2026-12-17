"""API interna entre servicios (D-07, ADR 0006 v2). Nunca se publica en el proxy C-02.

Cada vista declara la cuenta de servicio y el alcance que la pueden llamar. La PYME
siempre sale del token firmado, nunca del cuerpo: un servicio no puede actuar sobre
otra PYME aunque conozca sus identificadores.
"""
import uuid
from datetime import datetime, timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from django.db.models import Q
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.exceptions import APIException, NotFound, PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from aplicaciones.activos.models import Maquina
from aplicaciones.componentes.models import Componente, FichaDeModelo
from aplicaciones.alertas.models import Alerta, Diagnostico, Evidencia, EstadoDiagnostico, TipoEvidencia
from aplicaciones.alertas.evidencia import referencias_verificables
from aplicaciones.alertas.serializadores import AlertaInternaSerializador
from aplicaciones.bitacora.models import Entrada
from aplicaciones.componentes.models import Repuesto
from aplicaciones.notificaciones.models import Notificacion
from aplicaciones.ordenes.models import Borrador
from aplicaciones.paros.models import Paro
from aplicaciones.pymes.models import Pyme
from aplicaciones.cuentas.models import Usuario

from .autenticacion import PermisoDeServicio, TokenDeServicio


class SolicitudInvalida(APIException):
    """422: la petición no cumple el esquema. El detalle no incluye el cuerpo recibido."""

    status_code = 422
    default_detail = "La solicitud no cumple el esquema de la API interna."
    default_code = "solicitud_invalida"


def pyme_de(request):
    """Única fuente de la PYME: el token de servicio verificado (nunca el cuerpo)."""
    return request.user.pyme_id


def base_de_diagnosticos(request):
    """Outbox: el alcance explícito de plataforma ve todas las PYMES; sin él, solo la del token (DT-104).

    `pyme=0` por sí solo no levanta el filtro: un token sin el claim de alcance es un error de
    configuración y se rechaza con 403 en vez de devolver silenciosamente «sin pendientes».
    """
    if pyme_de(request) == 0:
        if not request.user.plataforma:
            raise PermissionDenied("pyme=0 requiere el alcance explícito de plataforma.")
        return Diagnostico.objects.sin_filtro_de_pyme()
    return Diagnostico.objects.de(pyme_de(request))


class AlertaInternaVista(APIView):
    """`POST /api/interno/v1/alertas/`: C-05 (SA-03) crea una Alerta cuando el riesgo supera el Umbral."""

    authentication_classes = [TokenDeServicio]
    permission_classes = [PermisoDeServicio]
    cuentas_permitidas = {"SA-03"}
    alcance = "alertas:crear"

    @extend_schema(request=AlertaInternaSerializador, responses={201: None, 422: None, 404: None},
                   summary="Crear una Alerta (solo SA-03)")
    def post(self, request):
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


class ProgresoDelDiagnosticoSerializador(serializers.Serializer):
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
    def post(self, request):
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
    def post(self, request):
        ahora = timezone.now()
        # SA-02 con `pyme=0` es el worker del outbox: reclama de cualquier PYME. El token de
        # escritura del resultado sigue llevando la PYME real (ADR 0048 enmendada).
        base = base_de_diagnosticos(request)
        with transaction.atomic():
            diagnostico = (base
                           .select_for_update(skip_locked=True)
                           .filter(estado=EstadoDiagnostico.EN_PROCESO, disponible_en__lte=ahora)
                           .filter(Q(bloqueado_hasta__isnull=True) | Q(bloqueado_hasta__lt=ahora))
                           .order_by("creado_en").first())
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
    INTENTOS_MAXIMOS = 3

    @extend_schema(responses={200: None, 404: None, 409: None, 422: None},
                   summary="Liberar un Diagnóstico reclamado (outbox)")
    def post(self, request):
        try:
            diagnostico_id = int(request.data.get("diagnostico_id", 0))
        except (TypeError, ValueError):
            raise SolicitudInvalida() from None
        lease = str(request.data.get("lease") or "")
        base = base_de_diagnosticos(request)
        with transaction.atomic():
            diagnostico = get_object_or_404(base.select_for_update(), pk=diagnostico_id)
            ahora = timezone.now()
            # Solo el worker que recibió este lease puede liberar: otro worker pudo reclamar la fila (DT-89).
            if not lease or diagnostico.lease != lease or diagnostico.estado != EstadoDiagnostico.EN_PROCESO \
                    or diagnostico.bloqueado_hasta is None or diagnostico.bloqueado_hasta <= ahora:
                raise ConflictoDeDiagnostico()
            if diagnostico.intentos >= self.INTENTOS_MAXIMOS:
                diagnostico.estado = EstadoDiagnostico.INCOMPLETO
                diagnostico.bloqueado_hasta = None
                diagnostico.lease = ""
                diagnostico.save(update_fields=["estado", "bloqueado_hasta", "lease"])
                return Response({"estado": diagnostico.estado, "reintentar": False})
            diagnostico.bloqueado_hasta = None
            diagnostico.lease = ""
            diagnostico.disponible_en = ahora + timedelta(seconds=30 * diagnostico.intentos)
            diagnostico.save(update_fields=["bloqueado_hasta", "lease", "disponible_en"])
        return Response({"estado": diagnostico.estado, "reintentar": True})


class HistorialParosVista(APIView):
    """T-03 para AG-03: solo el historial de la Máquina de la Alerta, de la PYME del token."""

    authentication_classes = [TokenDeServicio]
    permission_classes = [PermisoDeServicio]
    cuentas_permitidas = {"SA-02"}
    alcance = "paros:leer"

    @extend_schema(responses={200: None, 404: None, 422: None}, summary="Historial de Paros (T-03)")
    def get(self, request):
        pyme_id = pyme_de(request)
        try:
            maquina_id = int(request.query_params.get("maquina_id", ""))
        except (TypeError, ValueError):
            raise SolicitudInvalida("Falta maquina_id.") from None
        # La máquina ajena no existe para quien llama: 404, no una lista vacía que revele su existencia.
        get_object_or_404(Maquina.objects.de(pyme_id), pk=maquina_id)

        desde = request.query_params.get("desde")
        if desde:
            try:
                datetime.fromisoformat(desde.replace("Z", "+00:00"))
            except ValueError:
                raise SolicitudInvalida("`desde` no es una fecha válida.") from None
        try:
            limite = int(request.query_params.get("limite", 100))
        except ValueError:
            raise SolicitudInvalida("`limite` no es entero.") from None
        if not 1 <= limite <= 100:
            raise SolicitudInvalida("`limite` debe estar entre 1 y 100.")

        consulta = Paro.objects.de(pyme_id).filter(maquina_id=maquina_id)
        if desde:
            consulta = consulta.filter(inicio__gte=desde)
        paros = consulta.order_by("-inicio")[:limite]
        return Response({"paros": [{
            "id": str(p.pk), "inicio": p.inicio.isoformat(), "fin": p.fin.isoformat() if p.fin else None,
            "tipo": p.tipo, "causa": p.causa,
        } for p in paros]})


class CatalogoRepuestosVista(APIView):
    """T-04 para AG-04: solo el catálogo de Repuestos de la PYME del token."""

    authentication_classes = [TokenDeServicio]
    permission_classes = [PermisoDeServicio]
    cuentas_permitidas = {"SA-02"}
    alcance = "catalogo:leer"

    @extend_schema(responses={200: None}, summary="Buscar Repuestos del catálogo (T-04)")
    def get(self, request):
        # El grafo envía la causa probable como frase; T-04 debe encontrar palabras del nombre.
        palabras = [p for p in request.query_params.get("texto", "")[:80].split() if len(p) >= 4]
        consulta = Repuesto.objects.de(pyme_de(request)).filter(activo=True)
        if palabras:
            filtro = Q()
            for palabra in palabras:
                filtro |= Q(nombre__icontains=palabra)
            consulta = consulta.filter(filtro)
        repuestos = consulta.order_by("nombre")[:50]
        return Response({"repuestos": [
            {"id": r.pk, "nombre": r.nombre, "precio": str(r.precio), "aprobado": r.aprobado}
            for r in repuestos
        ]})


class BuscadorFichasVista(APIView):
    """T-06 (ADR 0030): ficha de la Máquina, con componentes aprobados por R-01.

    Solo se devuelven componentes con `aprobado=True`: una ficha sin aprobación
    humana no puede entrar al Diagnóstico. Sin coincidencia, 404 (no se inventa ficha).
    """

    authentication_classes = [TokenDeServicio]
    permission_classes = [PermisoDeServicio]
    cuentas_permitidas = {"SA-02"}
    alcance = "fichas:leer"

    @extend_schema(responses={200: None, 404: None}, summary="Buscar ficha técnica por marca y modelo (T-06)")
    def get(self, request):
        marca = request.query_params.get("marca", "")[:80]
        modelo = request.query_params.get("modelo", "")[:80]
        maquina = Maquina.objects.de(pyme_de(request)).filter(marca__icontains=marca, modelo__icontains=modelo).first()
        if maquina is None:
            raise NotFound("No hay ficha aprobada para esa marca y modelo.")
        pyme = pyme_de(request)
        ficha = (FichaDeModelo.objects.de(pyme)
                 .filter(marca__iexact=maquina.marca, modelo__iexact=maquina.modelo,
                         aprobado=True, activo=True)
                 .order_by("-fecha_verificacion", "-pk")
                 .first())
        componentes = Componente.objects.de(pyme).filter(aprobado=True, activo=True).order_by("nombre")
        return Response({
            "marca": maquina.marca, "modelo": maquina.modelo,
            "numero_serie": "",  # RNF-06: nunca sale del núcleo hacia el Asistente de IA
            "ficha_id": ficha.pk if ficha else None,
            "uso_previsto": ficha.uso_previsto if ficha else "",
            "mantenimiento": ficha.mantenimiento if ficha else [],
            "markdown": ficha.markdown if ficha else "",
            "componentes": [{"id": c.pk, "nombre": c.nombre, "tipo": c.tipo} for c in componentes],
            "fuentes": [{"fuente": c.fuente, "url_oficial": c.url_oficial,
                         "fecha_verificacion": c.fecha_verificacion.isoformat() if c.fecha_verificacion else None}
                        for c in componentes]
                       + ([{"fuente": ficha.fuente, "url_oficial": ficha.url_oficial,
                            "fecha_verificacion": ficha.fecha_verificacion.isoformat() if ficha.fecha_verificacion else None}]
                          if ficha else []),
        })


class PersonasDeLaPymeVista(APIView):
    """RNF-06: los nombres de la PYME del token, para enmascararlos antes de enviar datos al Asistente.

    Solo SA-02 con alcance `personas:leer`. Nunca devuelve correos ni datos de otra PYME.
    """

    authentication_classes = [TokenDeServicio]
    permission_classes = [PermisoDeServicio]
    cuentas_permitidas = {"SA-02"}
    alcance = "personas:leer"

    @extend_schema(responses={200: None}, summary="Nombres de la PYME para enmascarar (RNF-06)")
    def get(self, request):
        nombres = (Usuario.objects
                   .filter(pyme_id=pyme_de(request), is_active=True)
                   .exclude(nombre="")
                   .values_list("nombre", flat=True)
                   .order_by("nombre")[:200])
        return Response({"nombres": sorted(set(nombres))})


class MaquinasInternasVista(APIView):
    """ADR 0014/0055: SA-03 enumera máquinas y umbrales para alimentar el lote de C-05.

    Es una vista de plataforma: el `pyme` del token identifica a la cuenta de servicio, no
    filtra las máquinas. Solo existe en la API interna; C-02 devuelve 404 para `/api/interno/`.
    El filtro de PYME se levanta de forma explícita con `sin_filtro_de_pyme()` y el ámbito
    `maquinas:leer:todas` nunca se entrega a un usuario.
    """
    authentication_classes = [TokenDeServicio]
    permission_classes = [PermisoDeServicio]
    cuentas_permitidas = {"SA-03"}
    alcance = "maquinas:leer:todas"

    @extend_schema(responses={200: None}, summary="Máquinas y umbrales para el lote (solo SA-03)")
    def get(self, request):
        maquinas = (Maquina.objects.sin_filtro_de_pyme()
                    .order_by("pyme_id", "pk")
                    .values("pyme_id", "id", "umbral")[:1000])
        return Response({"maquinas": [
            {"pyme_id": m["pyme_id"], "maquina_id": m["id"], "umbral": float(m["umbral"])}
            for m in maquinas
        ]})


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


class EvidenciaInternaSerializador(serializers.Serializer):
    referencia = serializers.CharField(max_length=64)
    tipo = serializers.ChoiceField(choices=TipoEvidencia.choices)
    resumen = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")
    fecha = serializers.CharField(max_length=32, required=False, allow_blank=True, default="")
    fuente = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    pagina = serializers.IntegerField(min_value=0, required=False, allow_null=True, default=None)


class DiagnosticoInternoSerializador(serializers.Serializer):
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
    def post(self, request):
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
                Evidencia.objects.de(pyme_id).filter(diagnostico=diagnostico).delete()
                creado = True  # el resultado pasa a estar disponible: 201 para quien esperaba el placeholder
            for cita in datos["evidencia"]:
                Evidencia.objects.de(pyme_id).create(
                    pyme_id=pyme_id, diagnostico=diagnostico, tipo=cita["tipo"],
                    referencia=cita["referencia"], resumen=cita.get("resumen", ""), fecha=cita.get("fecha", ""),
                    fuente=cita.get("fuente", ""), pagina=cita.get("pagina"),
                )
        return Response({"id": diagnostico.pk}, status=status.HTTP_201_CREATED if creado else status.HTTP_200_OK)
