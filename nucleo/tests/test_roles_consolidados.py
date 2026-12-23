"""ADR 0021 y ADR 0065: en una PYME solo queda el Técnico (R-04); R-05 es el operador de plataforma.
Los códigos R-01, R-02 y R-03 quedan retirados: ninguna cuenta puede conservarlos."""
import importlib

import pytest
from django.apps import apps
from rest_framework.test import APIClient

from aplicaciones.cuentas.models import Usuario
from nucleo_comun.roles import Rol
from tests.conftest import CLAVE


def test_solo_existen_tecnico_y_operador_de_plataforma():
    assert {r.value for r in Rol} == {"R-04", "R-05"}


@pytest.mark.parametrize("retirado", ["R-01", "R-02", "R-03"])
def test_las_migraciones_pasan_los_roles_retirados_a_tecnico(retirado, pyme_a, db):
    u = Usuario.objects.create_user("viejo@prueba.mx", CLAVE, nombre="Persona", rol=retirado, pyme=pyme_a)
    for nombre, paso in (("0003_consolidar_roles", "consolidar"), ("0005_retirar_administrador_de_pyme", "pasar_a_tecnico")):
        getattr(importlib.import_module(f"aplicaciones.cuentas.migrations.{nombre}"), paso)(apps, None)
    u.refresh_from_db()
    assert u.rol == "R-04"


@pytest.mark.parametrize("retirado", ["R-01", "R-02", "R-03"])
def test_una_cuenta_con_un_rol_retirado_no_puede_nada(retirado, pyme_a, maquina_a, crear_borrador, db):
    """Si una cuenta conservara un código retirado, la denegación por defecto la deja sin acceso."""
    u = Usuario.objects.create_user("viejo@prueba.mx", CLAVE, nombre="Viejo", rol=retirado, pyme=pyme_a)
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION="Bearer " + c.post("/api/v1/auth/token/", {"email": u.email, "password": CLAVE}, format="json").json()["access"])
    b = crear_borrador(pyme_a, maquina_a)
    assert c.get("/api/v1/maquinas/").status_code == 403
    assert c.post(f"/api/v1/borradores/{b.pk}/aprobar/", {}, format="json").status_code == 403
