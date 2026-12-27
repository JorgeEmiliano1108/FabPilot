from django.urls import path

from .vistas import (BitacoraVista, BuzonVista, ClaveDeUsuarioVista, ComprobarVista, ComponentesVista, EstadoDeUsuarioVista, EventosVista, LicenciaVista, LogsVista, MaquinaVista,
                     PymeVista, TrazasVista, UsuarioVista, UsuariosVista)

urlpatterns = [
    path("componentes/", ComponentesVista.as_view()),
    path("bitacora/", BitacoraVista.as_view()),
    path("recomendaciones/", BuzonVista.as_view()),
    path("eventos/", EventosVista.as_view()),
    path("logs/", LogsVista.as_view()),
    path("trazas/", TrazasVista.as_view()),
    path("comprobar/", ComprobarVista.as_view()),
    path("pymes/", PymeVista.as_view()),
    path("pymes/<int:pk>/licencia/", LicenciaVista.as_view()),
    path("usuarios/", UsuarioVista.as_view()),
    path("usuarios/listado/", UsuariosVista.as_view()),
    path("usuarios/<int:pk>/estado/", EstadoDeUsuarioVista.as_view()),
    path("usuarios/<int:pk>/clave/", ClaveDeUsuarioVista.as_view()),
    path("maquinas/", MaquinaVista.as_view()),
]
