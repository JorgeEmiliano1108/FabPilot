import re
from dataclasses import asdict
from typing import Any

from django.db import IntegrityError, transaction
from django.utils import timezone

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema, extend_schema_field
from rest_framework import mixins, serializers, status
from rest_framework.decorators import action
from rest_framework.exceptions import APIException, ParseError
from rest_framework.parsers import MultiPartParser
from rest_framework.request import Request
from rest_framework.response import Response

from nucleo_comun.errores import Conflicto, SolicitudInvalida, cuerpo_de
from nucleo_comun.roles import Rol
from nucleo_comun.vistas import VistaDePyme

from aplicaciones.activos.models import Maquina
from aplicaciones.bitacora.models import Entrada
from aplicaciones.cuentas.autenticado import pyme_del_usuario, usuario_de

from . import importar, importacion
from .models import Paro
from .serializadores import (
    CerrarParoSerializador,
    CorregirParoSerializador,
    LoteParosSerializador,
    PaginaDeParosSerializador,
    ParoSerializador,
)


class ArchivoNoProcesable(APIException):
    """422: el archivo se rechaza entero (cabecera, tamaño, codificación…)."""

    status_code = 422
    default_detail = "El archivo no se puede procesar."
    default_code = "archivo_no_procesable"
    errores: list[dict[str, Any]] | None = None  # filas rechazadas; el manejador de errores las lee como extensión del problema


@extend_schema_field(OpenApiTypes.BINARY)
class CampoArchivo(serializers.FileField):
    pass


class ImportacionSerializador(serializers.Serializer[Any]):
    """Solo describe la petición en el contrato: el cuerpo se lee a mano para limitar el tamaño antes de procesarlo."""

    archivo = CampoArchivo(help_text="CSV en UTF-8 con las columnas maquina, tipo, causa, inicio y fin.")
    huella = serializers.CharField(required=False, help_text="SHA-256 de la vista previa: con ella la petición CONFIRMA; sin ella solo previsualiza.")


class ResumenSerializador(serializers.Serializer[Any]):
    huella = serializers.CharField()
    confirmada = serializers.BooleanField()
    nuevas = serializers.IntegerField()
    ya_existentes = serializers.IntegerField()
    importadas = serializers.IntegerField()
    errores_total = serializers.IntegerField()
    errores = serializers.ListField(child=serializers.DictField())


HUELLA = re.compile(r"^[0-9a-f]{64}$")


class ParoVista(mixins.CreateModelMixin, mixins.RetrieveModelMixin, VistaDePyme):
    modelo = Paro
    # RF-21: `list` pagina a mano (`limite`/`offset`) y responde `{total, offset, limite, paros}`;
    # el paginador global de DRF no interviene y no debe anunciar `page`/`page_size`.
    pagination_class = None
    # Matriz §6.1: registrar un paro en línea lo pueden hacer R-01 y R-04 (RF-05).
    roles_por_accion = {
        "create": {Rol.ADMIN, Rol.TECNICO},
        "retrieve": {Rol.ADMIN, Rol.TECNICO},
        "sincronizar": {Rol.TECNICO},
        "importar": {Rol.ADMIN},
        "list": {Rol.ADMIN, Rol.TECNICO},   # RF-21: historial por máquina
        "cerrar": {Rol.ADMIN, Rol.TECNICO}, # RF-05: cerrar un paro abierto (UC-02)
        "corregir": {Rol.ADMIN},            # RF-05: solo el Administrador corrige un paro cerrado
        "revisar": {Rol.ADMIN},             # Matriz §3.3: confirma un paro que llegó con el reloj desfasado
    }

    def get_serializer_class(self) -> type[serializers.BaseSerializer[Any]]:
        if self.action in ("create", "list", "retrieve", "cerrar", "corregir", "revisar"):
            return ParoSerializador
        return LoteParosSerializador

    def get_serializer_context(self) -> dict[str, Any]:
        contexto = dict(super().get_serializer_context())
        contexto["pyme"] = pyme_del_usuario(self.request)
        return contexto

    def create(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        """Idempotencia por `uuid_cliente`: un reenvío devuelve el Paro existente (RF-13 parcial)."""
        uuid_cliente = cuerpo_de(request).get("uuid_cliente")
        if uuid_cliente is not None:
            serializador = self.get_serializer(data=request.data)
            if not serializador.is_valid():
                raise SolicitudInvalida(campos=serializador.errors)
            uuid_cliente = serializador.validated_data.get("uuid_cliente")
            if uuid_cliente is not None:
                existente = Paro.objects.de(pyme_del_usuario(request)).filter(uuid_cliente=uuid_cliente).first()
                if existente is not None:
                    return Response({"id": existente.pk, "duplicado": True}, status=status.HTTP_200_OK)
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializador: serializers.BaseSerializer[Any]) -> None:
        serializador.save(pyme=pyme_del_usuario(self.request), registrado_por=usuario_de(self.request),
                          captured_at=serializador.validated_data["inicio"])

    @extend_schema(
        parameters=[
            OpenApiParameter("maquina_id", OpenApiTypes.INT, description="Filtra el historial a una máquina."),
            OpenApiParameter("limite", OpenApiTypes.INT, description="Tope de filas de la página (100 por defecto y máximo)."),
            OpenApiParameter("offset", OpenApiTypes.INT,
                             description="Filas a saltar; la página siguiente empieza en el número ya cargado."),
        ],
        responses={200: PaginaDeParosSerializador(many=False)},
    )
    def list(self, request: Request) -> Response:
        """RF-21: historial paginado, siempre de la PYME del token."""
        consulta = self.get_queryset()
        maquina_id = request.query_params.get("maquina_id", "")
        if maquina_id.isdigit():
            consulta = consulta.filter(maquina_id=int(maquina_id))
        try:
            limite = min(max(1, int(request.query_params.get("limite", 100))), 100)
            offset = max(0, int(request.query_params.get("offset", 0)))
        except ValueError:
            raise ParseError("`limite` y `offset` deben ser enteros.") from None
        total = consulta.count()
        filas = consulta.order_by("-inicio")[offset:offset + limite]
        return Response({
            "total": total, "offset": offset, "limite": limite,
            "paros": [{
                "id": p.pk, "maquina_id": p.maquina_id, "inicio": p.inicio, "fin": p.fin,
                "tipo": p.tipo, "causa": p.causa, "requiere_revision": p.requiere_revision,
            } for p in filas],
        })

    def _bitacora(self, paro: Paro, accion: str, tipo: str = Entrada.Tipo.CIERRE_PARO) -> None:
        """RF-11: cada cierre o corrección deja una entrada de solo inserción con referencia al paro."""
        Entrada.objects.create(
            pyme=pyme_del_usuario(self.request),
            actor_tipo=Entrada.ActorTipo.PERSONA,
            usuario=usuario_de(self.request),
            cuenta_servicio="",
            maquina=paro.maquina,
            tipo=tipo,
            accion=accion,
            referencia=f"paro:{paro.pk}",
        )

    @extend_schema(
        request=CerrarParoSerializador,
        responses={200: ParoSerializador, 409: OpenApiResponse(description="El paro ya está cerrado."),
                   422: OpenApiResponse(description="El fin no es posterior al inicio.")},
    )
    @action(detail=True, methods=["patch"], url_path="cerrar")
    def cerrar(self, request: Request, pk: str | None = None) -> Response:
        """RF-05: el Técnico o el Administrador cierran un paro abierto con una hora de fin válida."""
        paro = self.get_object()
        serializador = CerrarParoSerializador(data=request.data)
        serializador.is_valid(raise_exception=True)
        fin = serializador.validated_data["fin"]
        with transaction.atomic():
            # Bloqueo de fila: dos cierres simultáneos no pueden duplicar la entrada de Bitácora.
            paro = Paro.objects.de(pyme_del_usuario(self.request)).select_for_update().get(pk=paro.pk)
            if paro.fin is not None:
                raise Conflicto("El paro ya está cerrado; solo el Administrador puede corregirlo.")
            if fin <= paro.inicio:
                raise SolicitudInvalida("El fin debe ser posterior al inicio.")
            paro.fin = fin
            paro.save(update_fields=["fin"])
            self._bitacora(paro, f"Cerró el paro {paro.pk} de {paro.maquina.nombre}")
        return Response(self.get_serializer(paro).data)

    @extend_schema(
        request=CorregirParoSerializador,
        responses={200: ParoSerializador, 409: OpenApiResponse(description="El paro está abierto y no se puede corregir."),
                   422: OpenApiResponse(description="Datos de corrección inválidos.")},
    )
    @action(detail=True, methods=["patch"], url_path="corregir")
    def corregir(self, request: Request, pk: str | None = None) -> Response:
        """RF-05: solo el Administrador corrige fin, tipo o causa de un paro ya cerrado."""
        paro = self.get_object()
        serializador = CorregirParoSerializador(data=request.data)
        serializador.is_valid(raise_exception=True)
        datos = dict(serializador.validated_data)
        with transaction.atomic():
            paro = Paro.objects.de(pyme_del_usuario(self.request)).select_for_update().get(pk=paro.pk)
            if paro.fin is None:
                raise Conflicto("El paro está abierto; ciérralo antes de corregirlo.")
            fin = datos.get("fin", paro.fin)
            if fin <= paro.inicio:
                raise SolicitudInvalida("El fin debe ser posterior al inicio.")
            for campo, valor in datos.items():
                setattr(paro, campo, valor)
            paro.requiere_revision = False  # corregirlo es revisarlo
            paro.save(update_fields=[*datos, "requiere_revision"])
            self._bitacora(paro, f"Corrigió el paro {paro.pk} de {paro.maquina.nombre}",
                           tipo=Entrada.Tipo.CORRECCION_PARO)
        return Response(self.get_serializer(paro).data)

    @extend_schema(
        request=None,
        responses={200: ParoSerializador, 409: OpenApiResponse(description="El paro no está pendiente de revisión.")},
    )
    @action(detail=True, methods=["patch"], url_path="revisar")
    def revisar(self, request: Request, pk: str | None = None) -> Response:
        """Matriz §3.3: el Administrador confirma un paro marcado y este pasa a contar en el análisis."""
        paro = self.get_object()
        with transaction.atomic():
            paro = Paro.objects.de(pyme_del_usuario(self.request)).select_for_update().get(pk=paro.pk)
            if not paro.requiere_revision:
                raise Conflicto("El paro no está pendiente de revisión.")
            paro.requiere_revision = False
            paro.save(update_fields=["requiere_revision"])
            self._bitacora(paro, f"Confirmó el paro {paro.pk} de {paro.maquina.nombre}",
                           tipo=Entrada.Tipo.CORRECCION_PARO)
        return Response(self.get_serializer(paro).data)

    @extend_schema(
        request=LoteParosSerializador,
        responses={200: OpenApiResponse(description="Un resultado por UUID: creado, duplicado o error."),
                   403: OpenApiResponse(description="El rol no puede sincronizar."),
                   422: OpenApiResponse(description="Lote vacío,UUID repetido, más de 100 paros o dato inválido.")},
    )
    @action(detail=False, methods=["post"], url_path="sincronizar")
    def sincronizar(self, request: Request) -> Response:
        """RF-13 / Matriz §3.3: un lote por PYME con UUID idempotente, dos tiempos y reglas de conflicto.

        El servidor prevalece: un UUID conocido nunca se sobrescribe. Una discrepancia en el cierre
        deja entrada de Bitácora y se conserva el primer cierre válido. Si `enviado_en` difiere del
        servidor más de 5 minutos, el paro se guarda marcado y no entra al análisis hasta revisarlo.
        """
        serializador = LoteParosSerializador(data=request.data)
        if not serializador.is_valid():
            raise SolicitudInvalida(campos=serializador.errors)
        pyme = pyme_del_usuario(request)
        usuario = usuario_de(request)
        # El desfase se mide con la hora de envío, no con la de captura: esperar en la cola no es un reloj mal puesto.
        enviado_en = serializador.validated_data.get("enviado_en")
        reloj_desfasado = enviado_en is not None and abs((timezone.now() - enviado_en).total_seconds()) > 300
        resultados: list[dict[str, Any]] = []

        for dato in serializador.validated_data["paros"]:
            uuid = dato["uuid_cliente"]
            base = {"uuid_cliente": str(uuid)}
            maquina = Maquina.objects.de(pyme).filter(pk=dato["maquina_id"]).first()
            if maquina is None:
                resultados.append({**base, "estado": "error", "detalle": "La máquina no pertenece a la PYME."})
                continue

            existente = Paro.objects.de(pyme).filter(uuid_cliente=uuid).first()
            if existente is not None:
                if (dato.get("fin") is not None and existente.fin is not None
                        and dato["fin"] != existente.fin):
                    Entrada.objects.create(
                        pyme=pyme, actor_tipo=Entrada.ActorTipo.PERSONA, usuario=usuario,
                        cuenta_servicio="", maquina=maquina, tipo=Entrada.Tipo.CIERRE_PARO,
                        accion=f"sincronizacion:{str(uuid)[:16]} cierre doble",
                        referencia=f"paro:{existente.pk}",
                    )
                resultados.append({**base, "estado": "duplicado", "id": existente.pk})
                continue

            try:
                with transaction.atomic():
                    paro = Paro.objects.create(
                        pyme=pyme, maquina=maquina, inicio=dato["inicio"], fin=dato.get("fin"),
                        tipo=dato["tipo"], causa=dato["causa"], uuid_cliente=uuid,
                        captured_at=dato["captured_at"], registrado_por=usuario, requiere_revision=reloj_desfasado,
                    )
            except IntegrityError:
                # Otro dispositivo ganó la carrera por el UUID: el servidor prevalece sin duplicar.
                ganador = Paro.objects.de(pyme).filter(uuid_cliente=uuid).first()
                resultados.append({**base, "estado": "duplicado", "id": ganador.pk if ganador else None})
                continue
            resultados.append({**base, "estado": "creado", "id": paro.pk})

        return Response({"resultados": resultados})

    @extend_schema(
        request={"multipart/form-data": ImportacionSerializador},
        responses={200: ResumenSerializador, 400: OpenApiResponse(description="Falta el archivo o la huella no tiene forma de SHA-256."),
                   403: OpenApiResponse(description="El rol no puede importar."), 409: OpenApiResponse(description="El archivo cambió desde la vista previa, o otra importación ganó."),
                   422: OpenApiResponse(description="El archivo se rechaza entero.")},
    )
    @action(detail=False, methods=["post"], url_path="importar", parser_classes=[MultiPartParser])
    def importar(self, request: Request) -> Response:
        """Importar el historial de paros desde un CSV (RF-18, ADR 0020). Sin `huella`: vista previa, no escribe nada. Con la `huella` de la vista previa: confirma."""
        archivo = request.FILES.get("archivo")
        if archivo is None:
            raise ParseError("Falta el archivo.")
        if (archivo.size or 0) > importacion.LIMITE_BYTES:                    # sin leerlo: el tamaño lo informa el analizador de la petición
            respuesta = ArchivoNoProcesable("El archivo supera el tamaño máximo permitido.")
            respuesta.errores = [{"fila": 0, "columna": None, "motivo": "El archivo supera el tamaño máximo permitido."}]
            raise respuesta
        contenido = archivo.read()
        huella = cuerpo_de(request).get("huella")
        try:
            if huella is None:
                resumen = importar.previsualizar(pyme=pyme_del_usuario(request), contenido=contenido)
            else:
                if not HUELLA.match(str(huella)):
                    raise ParseError("La huella no es válida.")
                resumen = importar.confirmar(pyme=pyme_del_usuario(request), usuario=usuario_de(request), contenido=contenido, huella=str(huella))
        except importar.ArchivoInvalido as e:
            respuesta = ArchivoNoProcesable(str(e))
            respuesta.errores = [{"fila": x.numero, "columna": x.columna, "motivo": x.motivo} for x in e.errores]
            raise respuesta from None
        except importar.ArchivoCambiado:
            raise Conflicto("El archivo cambió desde la vista previa: vuelve a previsualizarlo.") from None
        except importar.ImportacionEnConflicto:
            raise Conflicto("Otra importación del mismo archivo ya está en curso: vuelve a previsualizarlo.") from None
        return Response(asdict(resumen))
