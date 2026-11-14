"""D-33 / ADR 0021 / PL-79: los roles humanos de una PYME se consolidan en Administrador (R-01 = antes R-01 + R-02 + R-03) y Técnico (R-04).
R-05 (operador de plataforma) sigue fuera de la PYME. Los códigos R-02 y R-03 quedan retirados: ninguna cuenta puede conservarlos."""
import importlib

import pytest
from django.apps import apps
from rest_framework.test import APIClient

from aplicaciones.cuentas.models import Usuario
from nucleo_comun.roles import Rol
from tests.conftest import CLAVE


def test_solo_existen_administrador_tecnico_y_operador_de_plataforma():
    assert {r.value for r in Rol} == {"R-01", "R-04", "R-05"}
    assert Rol.ADMIN.label == "Administrador de la PYME" and Rol.TECNICO.label == "Técnico"


@pytest.mark.parametrize("retirado", ["R-02", "R-03"])
def test_la_migracion_pasa_los_roles_retirados_a_administrador(retirado, pyme_a, db):
    migracion = importlib.import_module("aplicaciones.cuentas.migrations.0003_consolidar_roles")
    u = Usuario.objects.create_user(f"{retirado.lower()}@prueba.mx", CLAVE, nombre="Persona", rol=retirado, pyme=pyme_a)
    tecnico = Usuario.objects.create_user("tec@prueba.mx", CLAVE, nombre="Técnico", rol="R-04", pyme=pyme_a)
    migracion.consolidar(apps, None)
    u.refresh_from_db(); tecnico.refresh_from_db()
    assert (u.rol, tecnico.rol) == ("R-01", "R-04")


@pytest.mark.parametrize("retirado", ["R-02", "R-03"])
def test_una_cuenta_con_un_rol_retirado_no_puede_nada(retirado, pyme_a, maquina_a, crear_borrador, db):
    """Si una cuenta conservara un código retirado, la denegación por defecto la deja sin acceso."""
    u = Usuario.objects.create_user("viejo@prueba.mx", CLAVE, nombre="Viejo", rol=retirado, pyme=pyme_a)
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION="Bearer " + c.post("/api/v1/auth/token/", {"email": u.email, "password": CLAVE}, format="json").json()["access"])
    b = crear_borrador(pyme_a, maquina_a)
    assert c.get("/api/v1/maquinas/").status_code == 403
    assert c.post(f"/api/v1/borradores/{b.pk}/aprobar/", {}, format="json").status_code == 403
