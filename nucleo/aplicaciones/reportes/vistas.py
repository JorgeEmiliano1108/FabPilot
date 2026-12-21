"""RF-22: informe técnico Markdown determinista, generado en C-03 y descargable desde la app."""
from django.http import HttpResponse
from rest_framework.exceptions import NotFound
from rest_framework.views import APIView

from nucleo_comun.errores import SolicitudInvalida
from nucleo_comun.permisos import RolPermitido
from nucleo_comun.roles import Rol

from aplicaciones.activos.models import Maquina
from aplicaciones.alertas.models import Alerta, Diagnostico
from aplicaciones.bitacora.models import Entrada
from aplicaciones.paros.models import Paro

from . import plantilla


class InformeTecnicoVista(APIView):
    permission_classes = [RolPermitido]
    action = "get"  # RolPermitido lee `view.action`; una APIView no lo define por sí sola
    roles_por_accion = {"get": {Rol.ADMIN, Rol.TECNICO}}

    def get(self, request):
        maquina_id = request.query_params.get("maquina_id", "")
        if not maquina_id.isdigit():
            raise SolicitudInvalida("Falta maquina_id.")
        maquina = Maquina.objects.de(request.user.pyme).filter(pk=int(maquina_id)).first()
        if maquina is None:
            raise NotFound("Esa máquina no existe en tu PYME.")

        contenido = plantilla.generar(
            pyme=request.user.pyme, maquina=maquina,
            alertas=list(Alerta.objects.de(request.user.pyme).filter(maquina=maquina)),
            diagnosticos=list(Diagnostico.objects.de(request.user.pyme)),
            paros=list(Paro.analizables(request.user.pyme).filter(maquina=maquina)),
            entradas=list(Entrada.objects.de(request.user.pyme).filter(maquina=maquina)),
        )
        respuesta = HttpResponse(contenido, content_type="text/markdown; charset=utf-8")
        respuesta["Content-Disposition"] = f'attachment; filename="informe-maquina-{maquina.pk}.md"'
        return respuesta
