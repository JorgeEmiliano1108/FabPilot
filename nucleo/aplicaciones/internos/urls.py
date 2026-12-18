from django.urls import path

from aplicaciones.conocimiento.vistas import BuscadorConocimientoVista
from aplicaciones.observacion.vistas import RegistrarLogsVista

from .borradores import CrearBorradorVista
from .catalogo import (BuscadorFichasVista, CatalogoRepuestosVista, HistorialParosVista, MaquinasInternasVista,
                       PersonasDeLaPymeVista)
from .diagnosticos import (AlertaInternaVista, DiagnosticoInternoVista, LiberarDiagnosticoVista,
                           ProgresoDelDiagnosticoVista, ReclamarDiagnosticoVista)

urlpatterns = [
    path("alertas/", AlertaInternaVista.as_view()),
    path("diagnosticos/progreso/", ProgresoDelDiagnosticoVista.as_view()),
    path("diagnosticos/reclamar/", ReclamarDiagnosticoVista.as_view()),
    path("diagnosticos/liberar/", LiberarDiagnosticoVista.as_view()),
    path("diagnosticos/", DiagnosticoInternoVista.as_view()),
    path("conocimiento/buscar/", BuscadorConocimientoVista.as_view()),
    path("paros/", HistorialParosVista.as_view()),
    path("repuestos/", CatalogoRepuestosVista.as_view()),
    path("fichas/", BuscadorFichasVista.as_view()),
    path("borradores/", CrearBorradorVista.as_view()),
    path("personas/", PersonasDeLaPymeVista.as_view()),
    path("maquinas/", MaquinasInternasVista.as_view()),
    path("logs/", RegistrarLogsVista.as_view()),
]
