"""`DEMO_CLAVE` sirve para crear las cuentas de la demo; a partir de ahí la clave vive en la base (ADR 0068)."""
import pytest
from django.core.management import call_command

from aplicaciones.cuentas.models import Usuario

INICIAL, OTRA, PROPIA = "clave-inicial-de-prueba-1", "clave-nueva-del-entorno-2", "clave-que-puso-la-persona-3"
CUENTAS = [("sembrar_demo", "tecnico@demo.fabpilot.mx"), ("crear_administrador", "admin@demo.fabpilot.mx")]


@pytest.fixture
def entorno(monkeypatch, db):
    monkeypatch.delenv("DEMO_RESTABLECER_CLAVE", raising=False)
    monkeypatch.setenv("DEMO_CLAVE", INICIAL)
    return monkeypatch


def _arrancar(comando, correo):
    call_command(comando)
    return Usuario.objects.get(email=correo)


@pytest.mark.parametrize("comando, correo", CUENTAS)
def test_un_arranque_no_deshace_la_clave_guardada_en_la_base(comando, correo, entorno):
    usuario = _arrancar(comando, correo)
    assert usuario.check_password(INICIAL)
    usuario.set_password(PROPIA)
    usuario.save(update_fields=["password"])

    entorno.setenv("DEMO_CLAVE", OTRA)
    usuario = _arrancar(comando, correo)

    assert usuario.check_password(PROPIA)


@pytest.mark.parametrize("comando, correo", CUENTAS)
def test_restablecer_aplica_la_clave_del_entorno_y_corta_las_sesiones(comando, correo, entorno):
    version = _arrancar(comando, correo).version_de_sesion
    Usuario.objects.filter(email=correo).update(is_active=False)

    entorno.setenv("DEMO_CLAVE", OTRA)
    entorno.setenv("DEMO_RESTABLECER_CLAVE", "true")
    usuario = _arrancar(comando, correo)

    assert usuario.check_password(OTRA)
    assert usuario.is_active, "recuperar el acceso incluye reactivar la cuenta"
    assert usuario.version_de_sesion == version + 1


@pytest.mark.parametrize("comando, correo", CUENTAS)
def test_un_arranque_no_reactiva_una_cuenta_desactivada(comando, correo, entorno):
    _arrancar(comando, correo)
    Usuario.objects.filter(email=correo).update(is_active=False)

    assert not _arrancar(comando, correo).is_active


@pytest.mark.parametrize("valor, avisa", [("true", True), ("", False)])
def test_el_arranque_avisa_mientras_la_recuperacion_siga_puesta(valor, avisa, entorno, capsys):
    entorno.setenv("DEMO_RESTABLECER_CLAVE", valor)

    call_command("preparar_arranque")

    assert ("quita DEMO_RESTABLECER_CLAVE" in capsys.readouterr().err) is avisa
