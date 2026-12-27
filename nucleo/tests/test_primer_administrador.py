"""P-S23 · DT-144 / RF-37: el primer Administrador nace de dos variables del despliegue y cambia su clave antes de hacer nada."""
import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from rest_framework.test import APIClient

from aplicaciones.cuentas.models import Usuario
from nucleo_comun.roles import Rol

CORREO = "duena@taller.mx"
TEMPORAL = "Temporal-de-arranque-2026"
NUEVA = "Mi-clave-definitiva-2026"
TOKEN, CAMBIO, YO = "/api/v1/auth/token/", "/api/v1/auth/clave/", "/api/v1/auth/yo/"
PANEL = "/api/observacion/v1/pymes/"


@pytest.fixture
def variables(monkeypatch):
    monkeypatch.setenv("ADMIN_INICIAL_CORREO", CORREO)
    monkeypatch.setenv("ADMIN_INICIAL_CLAVE", TEMPORAL)


def entrar(correo=CORREO, clave=TEMPORAL):
    cliente = APIClient()
    r = cliente.post(TOKEN, {"email": correo, "password": clave}, format="json")
    assert r.status_code == 200, r.content
    cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {r.json()['access']}")
    return cliente, r.json()


def test_se_crea_solo_si_no_hay_ningun_administrador(db, variables, capsys):
    call_command("crear_primer_administrador")
    call_command("crear_primer_administrador")

    u = Usuario.objects.get(rol=Rol.ADMINISTRADOR)
    assert (u.email, u.pyme, u.debe_cambiar_clave, u.is_staff, u.is_superuser) == (CORREO, None, True, False, False)
    assert u.check_password(TEMPORAL)
    assert TEMPORAL not in "".join(capsys.readouterr())


def test_con_un_administrador_las_variables_no_cambian_nada(db, variables, crear_usuario):
    crear_usuario(Rol.ADMINISTRADOR, None, email="otra@prueba.mx")
    call_command("crear_primer_administrador")
    assert not Usuario.objects.filter(email=CORREO).exists()


def test_sin_variables_no_crea_nada(db, monkeypatch):
    monkeypatch.delenv("ADMIN_INICIAL_CORREO", raising=False)
    monkeypatch.delenv("ADMIN_INICIAL_CLAVE", raising=False)
    call_command("crear_primer_administrador")
    assert not Usuario.objects.exists()


@pytest.mark.parametrize("correo, clave", [(CORREO, "abc-9x"), (CORREO, ""), ("no-es-correo", TEMPORAL), ("", TEMPORAL)])
def test_variables_incompletas_o_debiles_detienen_el_arranque_sin_mostrar_la_clave(db, monkeypatch, correo, clave):
    monkeypatch.setenv("ADMIN_INICIAL_CORREO", correo)
    monkeypatch.setenv("ADMIN_INICIAL_CLAVE", clave)
    with pytest.raises(CommandError) as error:
        call_command("crear_primer_administrador")
    assert not Usuario.objects.exists()
    assert not clave or clave not in str(error.value)


def test_con_la_clave_temporal_solo_puede_ver_su_perfil_y_cambiarla(db, variables):
    call_command("crear_primer_administrador")
    cliente, _ = entrar()

    assert cliente.get(YO).json()["debe_cambiar_clave"] is True
    r = cliente.get(PANEL)
    assert r.status_code == 403 and "contraseña" in r.json()["detail"]


def test_al_cambiarla_sigue_dentro_y_los_tokens_anteriores_mueren(db, variables):
    call_command("crear_primer_administrador")
    cliente, anteriores = entrar()

    r = cliente.post(CAMBIO, {"actual": TEMPORAL, "nueva": NUEVA}, format="json")

    assert r.status_code == 200, r.content
    assert cliente.get(PANEL).status_code == 401
    cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {r.json()['access']}")
    assert cliente.get(PANEL).status_code == 200
    assert cliente.get(YO).json()["debe_cambiar_clave"] is False
    viejo = APIClient().post("/api/v1/auth/refresh/", {"refresh": anteriores["refresh"]}, format="json")
    assert viejo.status_code == 401
    entrar(clave=NUEVA)


@pytest.mark.parametrize("cuerpo, campo", [
    ({"actual": "no-es-la-actual", "nueva": NUEVA}, "actual"),
    ({"actual": TEMPORAL, "nueva": "corta"}, "nueva"),
    ({"actual": TEMPORAL, "nueva": TEMPORAL}, "nueva"),
    ({}, "actual"),
])
def test_un_cambio_invalido_se_rechaza_sin_cerrar_la_sesion(db, variables, cuerpo, campo):
    call_command("crear_primer_administrador")
    cliente, _ = entrar()

    r = cliente.post(CAMBIO, cuerpo, format="json")

    assert r.status_code == 400 and campo in r.json()["campos"], r.content
    assert Usuario.objects.get().check_password(TEMPORAL)
    assert cliente.get(YO).status_code == 200


def test_adivinar_la_contrasena_actual_bloquea(db, crear_usuario, cliente_de, pyme_a):
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    estados = [cliente.post(CAMBIO, {"actual": f"mal-{n}", "nueva": NUEVA}, format="json").status_code for n in range(8)]
    assert 429 in estados and 200 not in estados


def test_las_cuentas_de_la_demo_no_cambian_la_clave_compartida(db, crear_usuario, cliente_de, pyme_a):
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a, email="tecnico@demo.fabpilot.mx"))
    from tests.conftest import CLAVE

    r = cliente.post(CAMBIO, {"actual": CLAVE, "nueva": NUEVA}, format="json")

    assert r.status_code == 403 and "demostración" in r.json()["detail"]
    assert cliente.get(YO).json()["debe_cambiar_clave"] is False


def test_sin_sesion_no_hay_cambio_de_clave(db):
    assert APIClient().post(CAMBIO, {"actual": "a", "nueva": NUEVA}, format="json").status_code == 401


def test_un_arranque_con_clientes_crea_a_su_administrador(db, variables, monkeypatch):
    monkeypatch.delenv("DEMO_CLAVE", raising=False)
    call_command("preparar_arranque")
    assert Usuario.objects.get().email == CORREO
