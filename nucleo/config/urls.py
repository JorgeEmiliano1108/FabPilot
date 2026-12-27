from django.conf import settings
from django.contrib import admin
from django.db import connection
from django.http import JsonResponse
from django.urls import include, path
from rest_framework.routers import SimpleRouter

from aplicaciones.ordenes.vistas import BorradoresRetiradosVista
from aplicaciones.portal.vistas import portal
from aplicaciones.activos.vistas import MaquinaVista, TableroVista
from aplicaciones.alertas.vistas import AlertaVista, DiagnosticoVista
from aplicaciones.bitacora.vistas import BitacoraVista
from aplicaciones.buzon.vistas import RecomendacionVista
from aplicaciones.conocimiento.vistas_ingesta import IngestaVista
from aplicaciones.conocimiento.vistas_manual import ManualVista
from aplicaciones.conversaciones.vistas import ConversacionVista
from aplicaciones.feedback.vistas import FeedbackVista, MetricasVista
from aplicaciones.componentes.vistas import ComponenteVista, FichaDeModeloVista
from aplicaciones.mantenimiento.vistas import MantenimientoVista, PlanDeMantenimientoVista
from aplicaciones.cuentas.vistas import CambioDeContrasena, AccesoConBloqueo, CierreDeSesion, Perfil, RefrescoConLimite
from aplicaciones.hoy.vistas import HoyVista
from aplicaciones.notificaciones.vistas import NotificacionVista
from aplicaciones.paros.vistas import ParoVista
from aplicaciones.reportes.vistas import InformeTecnicoVista


def salud(_request):
    """Sin credenciales y sin detalles internos (A02:2025). Verifica que C-07 responda."""
    try:
        with connection.cursor() as c:
            c.execute("SELECT 1")
    except Exception:
        return JsonResponse({"estado": "no disponible"}, status=503)
    return JsonResponse({"estado": "ok"})


router = SimpleRouter()
router.register("maquinas", MaquinaVista, basename="maquina")
router.register("paros", ParoVista, basename="paro")
router.register("alertas", AlertaVista, basename="alerta")
router.register("diagnosticos", DiagnosticoVista, basename="diagnostico")
router.register("bitacora", BitacoraVista, basename="bitacora")
router.register("componentes", ComponenteVista, basename="componente")
router.register("fichas-modelo", FichaDeModeloVista, basename="fichademodelo")
router.register("notificaciones", NotificacionVista, basename="notificacion")
router.register("manuales", ManualVista, basename="manual")
router.register("ingestas", IngestaVista, basename="ingesta")
router.register("conversaciones", ConversacionVista, basename="conversacion")

urlpatterns = [
    path("", portal),
    path("api/v1/salud", salud),
    path("api/v1/salud/", salud),  # el enlace se abre a mano: con barra no debe parecer caído
    path("api/v1/borradores/", BorradoresRetiradosVista.as_view()),
    path("api/v1/auth/token/", AccesoConBloqueo.as_view()),
    path("api/v1/auth/refresh/", RefrescoConLimite.as_view()),
    path("api/v1/auth/logout/", CierreDeSesion.as_view()),
    path("api/v1/auth/yo/", Perfil.as_view()),
    path("api/v1/auth/clave/", CambioDeContrasena.as_view()),
    path("api/v1/", include(router.urls)),
    path("api/v1/informes/tecnico/", InformeTecnicoVista.as_view()),
    path("api/v1/feedback/", FeedbackVista.as_view()),
    path("api/v1/recomendaciones/", RecomendacionVista.as_view()),
    path("api/v1/metricas/calidad/", MetricasVista.as_view()),
    path("api/v1/maquinas/<int:maquina_id>/plan-de-mantenimiento/", PlanDeMantenimientoVista.as_view()),
    path("api/v1/mantenimiento/", MantenimientoVista.as_view()),
    path("api/v1/tablero/", TableroVista.as_view({"get": "list"})),
    path("api/v1/hoy/", HoyVista.as_view()),
    path("api/interno/v1/", include("aplicaciones.internos.urls")),
    path("api/observacion/v1/", include("aplicaciones.observacion.urls")),
]
if settings.ADMIN_HABILITADO:
    urlpatterns += [path("api/admin/", admin.site.urls)]
