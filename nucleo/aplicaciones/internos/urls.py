from django.urls import path

from .vistas import AlertaInternaVista

urlpatterns = [path("alertas/", AlertaInternaVista.as_view())]
