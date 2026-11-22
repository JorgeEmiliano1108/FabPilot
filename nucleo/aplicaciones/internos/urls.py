from django.urls import path

from .herramientas import BorradoresInternosVista, ParosInternosVista, RepuestosInternosVista
from .vistas import AlertaInternaVista

urlpatterns = [
    path("alertas/", AlertaInternaVista.as_view()),
    path("paros/", ParosInternosVista.as_view()),
    path("repuestos/", RepuestosInternosVista.as_view()),
    path("borradores/", BorradoresInternosVista.as_view()),
]
