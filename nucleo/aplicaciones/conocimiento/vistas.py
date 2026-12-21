"""API interna de búsqueda de conocimiento para C-04 (T-07, ADR 0044)."""
from typing import Any

from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from . import repositorio
from ..internos.autenticacion import PermisoDeServicio, TokenDeServicio
from ..internos.comun import SolicitudInvalida, pyme_de


class BuscarConocimientoSerializador(serializers.Serializer[Any]):
    marca = serializers.CharField(max_length=80)
    modelo = serializers.CharField(max_length=80)
    consulta = serializers.CharField(max_length=200)
    embedding = serializers.ListField(child=serializers.FloatField(), required=False, allow_null=True,
                                      default=None, max_length=1024)
    top_k = serializers.IntegerField(min_value=1, max_value=10, required=False, default=5)


class FragmentoConocimientoSerializador(serializers.Serializer[Any]):
    fragmento_id = serializers.IntegerField()
    documento_id = serializers.IntegerField()
    pagina = serializers.IntegerField()
    texto = serializers.CharField()
    fuente = serializers.CharField()
    url = serializers.CharField()
    fecha_verificacion = serializers.CharField()
    hash_contenido = serializers.CharField()
    aprobado = serializers.BooleanField()


class BuscadorConocimientoVista(APIView):
    authentication_classes = [TokenDeServicio]
    permission_classes = [PermisoDeServicio]
    cuentas_permitidas = {"SA-02"}
    alcance = "conocimiento:leer"

    @extend_schema(request=BuscarConocimientoSerializador,
                   responses={200: FragmentoConocimientoSerializador(many=True), 403: None, 422: None},
                   summary="Buscar Fragmentos aprobados de conocimiento (T-07)")
    def post(self, request: Request) -> Response:
        esquema = BuscarConocimientoSerializador(data=request.data)
        if not esquema.is_valid():
            raise SolicitudInvalida()
        datos = esquema.validated_data
        fragmentos = repositorio.buscar(
            pyme_id=pyme_de(request), marca=datos["marca"], modelo=datos["modelo"],
            consulta=datos["consulta"], embedding=datos.get("embedding"), top_k=datos["top_k"],
        )
        return Response(FragmentoConocimientoSerializador(fragmentos, many=True).data)
