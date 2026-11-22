from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from aplicaciones.alertas.casos_de_uso import AlertaInvalida, MaquinaNoEncontrada, crear_alerta
from rest_framework.exceptions import NotFound
from aplicaciones.alertas.serializadores import AlertaSerializador

from .autenticacion import PermisoDeServicio, TokenDeServicio
from .serializadores import CrearAlertaSerializador


class AlertaInternaVista(APIView):
    """Endpoint interno para que C-05 cree alertas (SA-03, Matriz §6.2). No se publica en el proxy."""

    authentication_classes = [TokenDeServicio]
    permission_classes = [PermisoDeServicio]
    cuentas_permitidas = {"SA-03"}
    alcance = "alertas:crear"

    @extend_schema(request=CrearAlertaSerializador, responses={201: AlertaSerializador})
    def post(self, request):
        forma = CrearAlertaSerializador(data=request.data)
        if not forma.is_valid():
            return Response({"detalle": "La alerta no es válida.", "campos": forma.errors}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        datos = forma.validated_data
        try:
            alerta = crear_alerta(
                pyme_id=request.user.pyme_id,
                maquina_id=datos["maquina_id"],
                puntaje=datos["puntaje"],
                modelo_version=datos.get("modelo_version", ""),
                huella_datos=datos.get("huella_datos", ""),
                lecturas_ids=datos.get("lecturas_ids", []),
                traza_id=datos.get("traza_id", ""),
            )
        except MaquinaNoEncontrada:
            raise NotFound("La máquina no existe en la PYME.") from None
        except AlertaInvalida:
            return Response({"detalle": "El puntaje debe estar entre 0 y 1 y superar el umbral de la máquina."},
                            status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        return Response(AlertaSerializador(alerta).data, status=status.HTTP_201_CREATED)
