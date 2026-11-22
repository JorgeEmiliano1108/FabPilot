import re
from dataclasses import asdict

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_field
from rest_framework import mixins, serializers, status
from rest_framework.decorators import action
from rest_framework.exceptions import APIException, ParseError
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

from nucleo_comun.errores import Conflicto
from nucleo_comun.roles import Rol
from nucleo_comun.vistas import VistaDePyme

from . import importar, importacion
from .models import Paro
from .sincronizacion import sincronizar_paros
from .serializadores import LoteParosSerializador, ParoSerializador, ResumenSincronizacionSerializador


class ArchivoNoProcesable(APIException):
    """422: el archivo se rechaza entero (cabecera, tamaño, codificación…)."""

    status_code = 422
    default_detail = "El archivo no se puede procesar."
    default_code = "archivo_no_procesable"


@extend_schema_field(OpenApiTypes.BINARY)
class CampoArchivo(serializers.FileField):
    pass


class ImportacionSerializador(serializers.Serializer):
    """Solo describe la petición en el contrato: el cuerpo se lee a mano para limitar el tamaño antes de procesarlo."""

    archivo = CampoArchivo(help_text="CSV en UTF-8 con las columnas maquina, tipo, causa, inicio y fin.")
    huella = serializers.CharField(required=False, help_text="SHA-256 de la vista previa: con ella la petición CONFIRMA; sin ella solo previsualiza.")


class ResumenSerializador(serializers.Serializer):
    huella = serializers.CharField()
    confirmada = serializers.BooleanField()
    nuevas = serializers.IntegerField()
    ya_existentes = serializers.IntegerField()
    importadas = serializers.IntegerField()
    errores_total = serializers.IntegerField()
    errores = serializers.ListField(child=serializers.DictField())


HUELLA = re.compile(r"^[0-9a-f]{64}$")


class ParoVista(mixins.ListModelMixin, mixins.RetrieveModelMixin, VistaDePyme):
    modelo = Paro
    serializer_class = ParoSerializador
    # Matriz §6.1: registrar un paro sin conexión lo hace solo R-04 [propuesto, RF-13].
    roles_por_accion = {
        "list": {Rol.ADMIN, Rol.TECNICO},
        "retrieve": {Rol.ADMIN, Rol.TECNICO},
        "sincronizar": {Rol.TECNICO},
        "importar": {Rol.ADMIN},   # Matriz §6.1: importar el historial es del Administrador
    }

    def get_queryset(self):
        return super().get_queryset().select_related("maquina").order_by("-inicio")

    @extend_schema(
        request=LoteParosSerializador,
        responses={201: ResumenSincronizacionSerializador,
                   422: OpenApiResponse(description="El lote no cumple el esquema (UUID, fechas o tipo inválidos).")},
    )
    @action(detail=False, methods=["post"], url_path="sincronizar")
    def sincronizar(self, request):
        """Lote idempotente de paros del dispositivo (RF-13, Matriz §3.3). Solo R-04 (Matriz §6.1)."""
        forma = LoteParosSerializador(data=request.data)
        if not forma.is_valid():
            return Response({"detalle": "El lote de paros no es válido.", "campos": forma.errors},
                            status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        resumen = sincronizar_paros(
            pyme=request.user.pyme,
            usuario=request.user,
            items=[{**d, "uuid_cliente": d["uuid_cliente"]} for d in forma.validated_data["paros"]],
        )
        return Response(resumen, status=status.HTTP_201_CREATED)

    @extend_schema(
        request={"multipart/form-data": ImportacionSerializador},
        responses={200: ResumenSerializador, 400: OpenApiResponse(description="Falta el archivo o la huella no tiene forma de SHA-256."),
                   403: OpenApiResponse(description="El rol no puede importar."), 409: OpenApiResponse(description="El archivo cambió desde la vista previa, o otra importación ganó."),
                   422: OpenApiResponse(description="El archivo se rechaza entero.")},
    )
    @action(detail=False, methods=["post"], url_path="importar", parser_classes=[MultiPartParser])
    def importar(self, request):
        """Importar el historial de paros desde un CSV (RF-18, ADR 0020). Sin `huella`: vista previa, no escribe nada. Con la `huella` de la vista previa: confirma."""
        archivo = request.FILES.get("archivo")
        if archivo is None:
            raise ParseError("Falta el archivo.")
        if archivo.size > importacion.LIMITE_BYTES:                    # sin leerlo: el tamaño lo informa el analizador de la petición
            respuesta = ArchivoNoProcesable("El archivo supera el tamaño máximo permitido.")
            respuesta.errores = [{"fila": 0, "columna": None, "motivo": "El archivo supera el tamaño máximo permitido."}]
            raise respuesta
        contenido = archivo.read()
        huella = request.data.get("huella")
        try:
            if huella is None:
                resumen = importar.previsualizar(pyme=request.user.pyme, contenido=contenido)
            else:
                if not HUELLA.match(str(huella)):
                    raise ParseError("La huella no es válida.")
                resumen = importar.confirmar(pyme=request.user.pyme, usuario=request.user, contenido=contenido, huella=str(huella))
        except importar.ArchivoInvalido as e:
            respuesta = ArchivoNoProcesable(str(e))
            respuesta.errores = [{"fila": x.numero, "columna": x.columna, "motivo": x.motivo} for x in e.errores]
            raise respuesta from None
        except importar.ArchivoCambiado:
            raise Conflicto("El archivo cambió desde la vista previa: vuelve a previsualizarlo.") from None
        except importar.ImportacionEnConflicto:
            raise Conflicto("Otra importación del mismo archivo ya está en curso: vuelve a previsualizarlo.") from None
        return Response(asdict(resumen))
