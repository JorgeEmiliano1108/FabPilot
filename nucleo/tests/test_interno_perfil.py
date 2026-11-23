"""S9 / T-06: perfil de Máquina para C-04, con aislamiento por PYME y sin fugas entre empresas."""
import time
from datetime import date
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from aplicaciones.activos.models import Componente, Maquina
from tests.claves import token as firmar

BASE = "/api/interno/v1/perfil/"


@pytest.fixture
def cliente_api():
    return APIClient()


def tk(scope, pyme_id=1, cuenta="SA-02"):
    return firmar(cuenta, scope=scope, pyme=pyme_id, exp=int(time.time()) + 300)


def llamar(cliente, pyme_id, maquina_id, scope="maquinas:leer", cuenta="SA-02"):
    cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {tk(scope, pyme_id, cuenta)}")
    return cliente.get(BASE, {"maquina_id": maquina_id}, format="json")


def test_t06_devuelve_ficha_y_componentes_de_la_pyme(crear_usuario, cliente_api, pyme_a, maquina_a):
    Maquina.objects.de(pyme_a).filter(pk=maquina_a.pk).update(
        fabricante="Haas", modelo="ST-20", tipo="torno", numero_serie="SN-1",
        fecha_puesta_en_marcha=date(2024, 11, 23), horas_de_operacion=Decimal("1000.50"),
    )
    Componente.objects.create(
        pyme=pyme_a, maquina=maquina_a, nombre="Rodamiento husillo", marca="SKF", modelo="6205",
        fecha_instalacion=date(2025, 1, 1), horas_al_instalar=Decimal("200"), vida_util_horas=Decimal("2000"),
        intervalo_mantenimiento_horas=Decimal("250"),
    )
    r = llamar(cliente_api, pyme_a.pk, maquina_a.pk)
    assert r.status_code == 200, r.content
    d = r.json()
    assert d["fabricante"] == "Haas" and d["modelo"] == "ST-20" and d["tipo"] == "torno"
    assert d["horas_de_operacion"] == 1000.5
    assert d["componentes"][0]["nombre"] == "Rodamiento husillo"
    assert d["componentes"][0]["vida_util_horas"] == 2000.0


def test_t06_no_cruza_pymes(cliente_api, pyme_a, pyme_b, maquina_b):
    assert llamar(cliente_api, pyme_a.pk, maquina_b.pk).status_code == 404


@pytest.mark.parametrize("scope,cuenta", [("repuestos:buscar", "SA-02"), ("maquinas:leer", "SA-03")])
def test_t06_exige_alcance_y_cuenta(cliente_api, pyme_a, maquina_a, scope, cuenta):
    assert llamar(cliente_api, pyme_a.pk, maquina_a.pk, scope=scope, cuenta=cuenta).status_code == 403


def test_maquina_publica_expone_ficha_sin_numero_de_serie(crear_usuario, cliente_de, pyme_a, maquina_a):
    from nucleo_comun.roles import Rol
    Maquina.objects.de(pyme_a).filter(pk=maquina_a.pk).update(fabricante="Haas", modelo="ST-20", tipo="torno", numero_serie="SN-SECRETO")
    d = cliente_de(crear_usuario(Rol.ADMIN, pyme_a)).get(f"/api/v1/maquinas/{maquina_a.pk}/").json()
    assert d["fabricante"] == "Haas" and d["modelo"] == "ST-20"
    assert "numero_serie" not in d
