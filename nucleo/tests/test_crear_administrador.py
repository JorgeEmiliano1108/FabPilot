"""R-05: el Administrador de la demo se crea con la clave del despliegue, sin imprimirla (ADR 0068)."""
from io import StringIO

import pytest
from django.core.management import call_command

from aplicaciones.cuentas.models import Usuario
from aplicaciones.observacion.management.commands.crear_administrador import CORREO
from nucleo_comun.roles import Rol

CLAVE = "Clave-demo-1234!"


@pytest.fixture(autouse=True)
def con_clave(monkeypatch, db):
    monkeypatch.setenv("DEMO_CLAVE", CLAVE)


def test_usa_la_clave_del_entorno_sin_imprimirla():
    salida = StringIO()
    call_command("crear_administrador", stdout=salida)

    usuario = Usuario.objects.get(email=CORREO)
    assert usuario.rol == Rol.ADMINISTRADOR and usuario.pyme is None
    assert usuario.check_password(CLAVE)
    assert CLAVE not in salida.getvalue() and CORREO in salida.getvalue()


def test_la_cuenta_admin_que_era_tecnico_pasa_a_administrador(crear_usuario, pyme_a):
    crear_usuario(Rol.TECNICO, pyme_a, email=CORREO)
    call_command("crear_administrador", stdout=StringIO())
    usuario = Usuario.objects.get(email=CORREO)
    assert usuario.rol == Rol.ADMINISTRADOR and usuario.pyme is None
