"""DT-57 / A07:2025: el login del admin de Django usa el MISMO bloqueo por cuenta+IP que la API (RF-01, DT-04/56).

El admin está deshabilitado por defecto; se prueba la forma directamente, sin habilitar la URL.
"""
import pytest

from aplicaciones.cuentas.forms_admin import FormularioDeAccesoAdmin
from nucleo_comun.roles import Rol
from tests.conftest import CLAVE


@pytest.fixture
def admin_user(crear_usuario, pyme_a):
    return crear_usuario(Rol.ADMIN, pyme_a)


def _form(admin_user, password, ip="198.51.100.1"):
    return FormularioDeAccesoAdmin(
        data={"username": admin_user.email, "password": password},
        request=type("R", (), {"META": {"REMOTE_ADDR": ip}})() if ip else None,
    )


def test_el_admin_bloquea_tras_cinco_fallos_y_no_evalua_la_contrasena_correcta(admin_user):
    for _ in range(5):
        assert not _form(admin_user, "mal").is_valid()
    # Con la cuenta bloqueada, la contraseña correcta TAMPOCO entra (el bloqueo no es oráculo).
    correcta = _form(admin_user, CLAVE)
    assert not correcta.is_valid()
    assert "bloqueada" in str(correcta.errors).lower() or "intentos" in str(correcta.errors).lower()


def test_un_acceso_correcto_reinicia_el_contador(admin_user):
    for _ in range(4):
        assert not _form(admin_user, "mal").is_valid()
    assert _form(admin_user, CLAVE).is_valid()          # el quinto intento es correcto: reinicia
    assert _form(admin_user, CLAVE).is_valid()          # la cuenta sigue usable


def test_el_admin_de_django_usa_la_forma_con_bloqueo():
    from django.contrib import admin
    from aplicaciones.cuentas.forms_admin import FormularioDeAccesoAdmin

    assert admin.site.login_form is FormularioDeAccesoAdmin
