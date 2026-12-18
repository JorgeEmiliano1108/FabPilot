"""DT-57 (A07:2025): el inicio de sesión del admin de Django comparte el bloqueo por intentos del acceso por API.

Se prueba por la interfaz que usa Django, `authenticate(request, ...)`, sin montar `/api/admin/` (está apagado por defecto)."""
import pytest
from django.contrib.auth import authenticate
from django.test import RequestFactory

from aplicaciones.cuentas.models import IntentoDeAcceso
from nucleo_comun.roles import Rol
from tests.conftest import CLAVE


def desde(ruta):
    return RequestFactory().post(ruta)


def intentar(request, email, password):
    return authenticate(request, username=email, password=password)


def test_el_sexto_intento_en_el_admin_queda_bloqueado_aunque_la_clave_sea_correcta(crear_usuario, pyme_a):
    u = crear_usuario(Rol.ADMIN, pyme_a)
    r = desde("/api/admin/login/")
    assert [intentar(r, u.email, "mal") for _ in range(5)] == [None] * 5

    assert intentar(r, u.email, CLAVE) is None          # el bloqueo no sirve de oráculo de la contraseña


def test_un_acceso_correcto_del_admin_reinicia_el_contador(crear_usuario, pyme_a):
    u = crear_usuario(Rol.ADMIN, pyme_a)
    r = desde("/api/admin/login/")
    for _ in range(4):
        intentar(r, u.email, "mal")
    assert intentar(r, u.email, CLAVE) == u
    assert [intentar(r, u.email, "mal") for _ in range(4)] == [None] * 4
    assert intentar(r, u.email, CLAVE) == u


def test_el_bloqueo_del_admin_no_cuenta_los_accesos_de_otras_rutas(crear_usuario, pyme_a):
    """El acceso por API ya cuenta sus propios fallos: no se suman dos veces."""
    u = crear_usuario(Rol.ADMIN, pyme_a)
    for _ in range(10):
        intentar(desde("/api/v1/auth/token/"), u.email, "mal")
    assert IntentoDeAcceso.objects.count() == 0
    assert intentar(desde("/api/admin/login/"), u.email, CLAVE) == u
