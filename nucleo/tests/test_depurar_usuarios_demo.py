"""R-05: la limpieza deja solo tres cuentas y falla cerrado si hay una cuenta no demo."""
from django.core.management import call_command
from django.core.management.base import CommandError

from aplicaciones.cuentas.models import Usuario
from aplicaciones.pymes.models import Pyme
from nucleo_comun.roles import Rol

CORREOS = ["tecnico@demo.fabpilot.mx", "admin@demo.fabpilot.mx", "vigilante@demo.fabpilot.mx"]


def _crear(correo, rol=Rol.TECNICO):
    pyme = None if rol == Rol.OPERADOR_PLATAFORMA else Pyme.objects.get_or_create(
        nombre="PYME demo de prueba", defaults={"limite_monto": "1000.00"})[0]
    return Usuario.objects.create_user(email=correo, password="x", nombre="Prueba", rol=rol, pyme=pyme)


def test_la_limpieza_guarda_la_lista_blanca_y_borra_el_resto(db):
    for correo in CORREOS:
        _crear(correo, rol=Rol.OPERADOR_PLATAFORMA if "vigilante" in correo else Rol.TECNICO if "admin" in correo else Rol.TECNICO)
    _crear("extra@demo.fabpilot.mx")

    call_command("depurar_usuarios_demo")

    assert set(Usuario.objects.values_list("email", flat=True)) == set(CORREOS)


def test_una_cuenta_no_demo_detiene_la_limpieza(db):
    for correo in CORREOS:
        _crear(correo)
    _crear("persona@empresa.mx")

    try:
        call_command("depurar_usuarios_demo")
    except CommandError:
        pass
    else:
        raise AssertionError("debía fallar cerrado")

    assert "persona@empresa.mx" in Usuario.objects.values_list("email", flat=True)
