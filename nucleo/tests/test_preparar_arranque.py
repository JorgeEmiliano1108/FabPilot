"""Render prepara la base en un solo proceso: cada arranque de Django cuesta unos 16 s con 0,1 CPU."""
import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from aplicaciones.cuentas.management.commands import preparar_arranque

DEMO = ["crear_administrador", "depurar_usuarios_demo", "limpiar_demo"]


@pytest.fixture
def pasos(monkeypatch):
    hechos, fallan = [], set()

    def anotar(nombre, *args, **kwargs):
        hechos.append(nombre)
        if nombre in fallan:
            raise CommandError("fallo simulado")

    monkeypatch.setattr(preparar_arranque, "call_command", anotar)
    return hechos, fallan


def test_sin_demo_clave_solo_migra_y_avisa_de_mantenimientos(pasos, monkeypatch):
    monkeypatch.delenv("DEMO_CLAVE", raising=False)
    call_command("preparar_arranque")

    assert pasos[0] == ["migrate", "crear_primer_administrador", "generar_notificaciones_mantenimiento"]


def test_con_demo_clave_siembra_en_orden(pasos, monkeypatch):
    monkeypatch.setenv("DEMO_CLAVE", "clave-desechable-de-pruebas")
    call_command("preparar_arranque")

    assert pasos[0] == ["migrate", *DEMO, "crear_primer_administrador", "generar_notificaciones_mantenimiento"]


@pytest.mark.parametrize("paso", ["depurar_usuarios_demo", "limpiar_demo", "generar_notificaciones_mantenimiento"])
def test_un_paso_accesorio_que_falla_avisa_y_deja_seguir(paso, pasos, monkeypatch, capsys):
    monkeypatch.setenv("DEMO_CLAVE", "clave-desechable-de-pruebas")
    pasos[1].add(paso)

    call_command("preparar_arranque")

    assert pasos[0][-1] == "generar_notificaciones_mantenimiento"
    assert f"AVISO: falló {paso}" in capsys.readouterr().err


@pytest.mark.parametrize("paso", ["migrate", "crear_administrador", "crear_primer_administrador"])
def test_un_paso_imprescindible_que_falla_detiene_el_arranque(paso, pasos, monkeypatch):
    monkeypatch.setenv("DEMO_CLAVE", "clave-desechable-de-pruebas")
    pasos[1].add(paso)

    with pytest.raises(CommandError):
        call_command("preparar_arranque")
