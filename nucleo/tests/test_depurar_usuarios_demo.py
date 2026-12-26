"""La demo conserva dos cuentas, Técnico y Administrador (ADR 0068), y falla cerrado si hay una cuenta no demo."""
import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from aplicaciones.cuentas.models import Usuario
from aplicaciones.observacion.models import EntradaDePlataforma
from nucleo_comun.roles import Rol

TECNICO, ADMINISTRADOR = "tecnico@demo.fabpilot.mx", "admin@demo.fabpilot.mx"


@pytest.fixture(autouse=True)
def cuentas_de_la_demo(crear_usuario, pyme_a):
    crear_usuario(Rol.TECNICO, pyme_a, email=TECNICO)
    crear_usuario(Rol.ADMINISTRADOR, None, email=ADMINISTRADOR)


def test_solo_quedan_las_dos_cuentas(crear_usuario, pyme_a):
    crear_usuario(Rol.TECNICO, pyme_a, email="extra@demo.fabpilot.mx")
    call_command("depurar_usuarios_demo")
    assert set(Usuario.objects.values_list("email", flat=True)) == {TECNICO, ADMINISTRADOR}


def test_una_cuenta_sobrante_con_bitacora_queda_sin_acceso(crear_usuario):
    """La bitácora no se borra: la antigua cuenta del vigilante se desactiva en vez de impedir la limpieza."""
    antigua = crear_usuario(Rol.ADMINISTRADOR, None, email="vigilante@demo.fabpilot.mx")
    EntradaDePlataforma.objects.create(actor=antigua, accion="listar usuarios", referencia="usuarios")
    call_command("depurar_usuarios_demo")
    antigua.refresh_from_db()
    assert not antigua.is_active
    assert set(Usuario.objects.filter(is_active=True).values_list("email", flat=True)) == {TECNICO, ADMINISTRADOR}


def test_una_cuenta_no_demo_detiene_la_limpieza(crear_usuario, pyme_a):
    crear_usuario(Rol.TECNICO, pyme_a, email="persona@empresa.mx")
    with pytest.raises(CommandError):
        call_command("depurar_usuarios_demo")
    assert Usuario.objects.filter(email="persona@empresa.mx").exists()


def test_el_aviso_no_escribe_correos_de_clientes(crear_usuario, pyme_a):
    """El mensaje acaba en el registro del servidor: no lleva datos personales."""
    crear_usuario(Rol.TECNICO, pyme_a, email="persona@empresa.mx")
    with pytest.raises(CommandError) as error:
        call_command("depurar_usuarios_demo")
    assert "persona@empresa.mx" not in str(error.value) and "1" in str(error.value)
