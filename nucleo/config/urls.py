from django.conf import settings
from django.contrib import admin
from django.db import connection
from django.http import JsonResponse
from django.urls import include, path
from rest_framework.routers import SimpleRouter

from aplicaciones.activos.vistas import MaquinaVista, TableroVista
from aplicaciones.alertas.vistas import AlertaVista
from aplicaciones.notificaciones.vistas import NotificacionVista
from aplicaciones.ordenes.vistas import BorradorVista
from aplicaciones.cuentas.vistas import AccesoConBloqueo, CierreDeSesion, Perfil, RefrescoConLimite
from aplicaciones.paros.vistas import ParoVista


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
router.register("borradores", BorradorVista, basename="borrador")
router.register("alertas", AlertaVista, basename="alerta")
router.register("tablero", TableroVista, basename="tablero")
router.register("notificaciones", NotificacionVista, basename="notificacion")

urlpatterns = [
    path("api/v1/salud", salud),
    path("api/v1/auth/token/", AccesoConBloqueo.as_view()),
    path("api/v1/auth/refresh/", RefrescoConLimite.as_view()),
    path("api/v1/auth/logout/", CierreDeSesion.as_view()),
    path("api/v1/auth/yo/", Perfil.as_view()),
    path("api/v1/", include(router.urls)),
    path("api/interno/v1/", include("aplicaciones.internos.urls")),
]
if settings.ADMIN_HABILITADO:
    urlpatterns += [path("api/admin/", admin.site.urls)]
