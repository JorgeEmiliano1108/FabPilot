from django.urls import path

from .vistas import BitacoraVista, ComponentesVista, MaquinaVista, PymeVista, UsuarioVista, UsuariosVista

urlpatterns = [
    path("componentes/", ComponentesVista.as_view()),
    path("bitacora/", BitacoraVista.as_view()),
    path("pymes/", PymeVista.as_view()),
    path("usuarios/", UsuarioVista.as_view()),
    path("usuarios/listado/", UsuariosVista.as_view()),
    path("maquinas/", MaquinaVista.as_view()),
]
