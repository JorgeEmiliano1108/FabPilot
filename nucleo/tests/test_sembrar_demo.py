"""Semilla de demo: idempotente, sin secretos en el repo y solo con DEMO_CLAVE (ADR 0040)."""
import pytest
from django.core.management import call_command

from aplicaciones.activos.models import Maquina
from aplicaciones.alertas.models import Diagnostico, Evidencia
from aplicaciones.cuentas.models import Usuario
from aplicaciones.pymes.models import Pyme
from nucleo_comun.roles import Rol


@pytest.mark.django_db
def test_sin_clave_no_siembra_nada(monkeypatch):
    monkeypatch.delenv("DEMO_CLAVE", raising=False)
    call_command("sembrar_demo")
    assert Usuario.objects.count() == 0
    assert Pyme.objects.count() == 0


@pytest.mark.django_db
def test_siembra_usuarios_roles_y_datos_minimos(monkeypatch):
    monkeypatch.setenv("DEMO_CLAVE", "clave-larga-de-prueba-123")
    call_command("sembrar_demo")

    tecnico = Usuario.objects.get(email="tecnico@demo.fabpilot.mx")
    assert tecnico.rol == Rol.TECNICO
    assert tecnico.check_password("clave-larga-de-prueba-123")
    pyme = Pyme.objects.get(pk=1)
    assert tecnico.pyme == pyme
    assert Usuario.objects.count() == 1, "el Administrador no pertenece a la PYME: lo crea crear_administrador"
    assert set(Maquina.objects.de(pyme).values_list("pk", flat=True)) == {7, 9}


@pytest.mark.django_db
def test_la_siembra_deja_una_alerta_con_diagnostico_y_evidencia(monkeypatch):
    monkeypatch.setenv("DEMO_CLAVE", "clave-larga-de-prueba-123")
    call_command("sembrar_demo")
    pyme = Pyme.objects.get(pk=1)

    diagnostico = Diagnostico.objects.de(pyme).get()
    assert diagnostico.alerta.maquina_id == 7
    assert diagnostico.causa_probable
    assert Evidencia.objects.de(pyme).filter(diagnostico=diagnostico).count() >= 1

    totales = (Diagnostico.objects.de(pyme).count(), Evidencia.objects.de(pyme).count())
    call_command("sembrar_demo")
    assert (Diagnostico.objects.de(pyme).count(), Evidencia.objects.de(pyme).count()) == totales


@pytest.mark.django_db
def test_repetir_la_siembra_no_duplica(monkeypatch):
    monkeypatch.setenv("DEMO_CLAVE", "clave-larga-de-prueba-123")
    call_command("sembrar_demo")
    pyme = Pyme.objects.get(pk=1)
    totales = (Usuario.objects.count(), Maquina.objects.de(pyme).count())
    call_command("sembrar_demo")
    assert (Usuario.objects.count(), Maquina.objects.de(pyme).count()) == totales
