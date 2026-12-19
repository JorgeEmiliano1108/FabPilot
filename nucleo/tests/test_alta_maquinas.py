"""Alta de máquinas desde la API (R-01, Matriz §6.1 «Registrar máquinas y umbrales por API (RF-03, ADR 0038)»).

La PYME la fija el token; la respuesta sigue siendo el serializador público actual
(`id`, `nombre`, `umbral`). No se abre PATCH/DELETE ni un listado nuevo.
"""
from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from aplicaciones.activos.models import Maquina
from nucleo_comun.roles import Rol
from tests.claves import token as firmar

URL = "/api/v1/maquinas/"


def cuerpo(**extra):
    return {
        "nombre": "Torno nuevo", "numero_serie": "SN-2026-001", "marca": "Haas",
        "modelo": "VF-2", "fecha_compra": "2026-01-15", "umbral": 0.70,
    } | extra


def test_r01_crea_la_maquina_en_su_pyme_y_devuelve_el_serializador_publico(crear_usuario, cliente_de, pyme_a, pyme_b):
    cliente = cliente_de(crear_usuario(Rol.ADMIN, pyme_a))

    r = cliente.post(URL, cuerpo(pyme=pyme_b.pk), format="json")

    assert r.status_code == 201, r.content
    assert set(r.json()) == {"id", "nombre", "umbral"}
    assert r.json()["nombre"] == "Torno nuevo"
    maquina = Maquina.objects.de(pyme_a).get()
    assert maquina.pyme == pyme_a
    assert maquina.numero_serie == "SN-2026-001"
    assert maquina.fecha_compra.isoformat() == "2026-01-15"
    assert not Maquina.objects.de(pyme_b).exists()


def test_numero_serie_unico_por_pyme(db, crear_usuario, cliente_de, pyme_a, pyme_b, maquina_a):
    maquina_a.numero_serie = "SN-2026-001"
    maquina_a.save(update_fields=["numero_serie"])
    cliente_a = cliente_de(crear_usuario(Rol.ADMIN, pyme_a, email="admin-a@prueba.mx"))
    cliente_b = cliente_de(crear_usuario(Rol.ADMIN, pyme_b, email="admin-b@prueba.mx"))

    assert cliente_a.post(URL, cuerpo(), format="json").status_code == 422
    # El mismo número de serie en otra PYME no colisiona (RF-02).
    assert cliente_b.post(URL, cuerpo(), format="json").status_code == 201


def test_fecha_compra_futura_se_rechaza(crear_usuario, cliente_de, pyme_a):
    cliente = cliente_de(crear_usuario(Rol.ADMIN, pyme_a))
    futura = timezone.localdate() + timedelta(days=1)

    r = cliente.post(URL, cuerpo(fecha_compra=futura.isoformat()), format="json")

    assert r.status_code == 422
    assert not Maquina.objects.de(pyme_a).exists()


# P-U02: validaciones de máquina y umbral (con test_fecha_compra_futura_se_rechaza y test_numero_serie_unico_por_pyme).
@pytest.mark.parametrize("umbral", [-0.01, 1.01, "alto"])
def test_umbral_fuera_de_0_a_1_se_rechaza(crear_usuario, cliente_de, pyme_a, umbral):
    cliente = cliente_de(crear_usuario(Rol.ADMIN, pyme_a))

    r = cliente.post(URL, cuerpo(umbral=umbral), format="json")

    assert r.status_code == 422
    assert not Maquina.objects.de(pyme_a).exists()


def test_r04_no_puede_crear_y_un_token_de_servicio_no_es_credencial_humana(
    crear_usuario, cliente_de, pyme_a
):
    tecnico = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    assert tecnico.post(URL, cuerpo(), format="json").status_code == 403
    assert tecnico.get(URL).status_code == 200  # la lectura actual no se rompe

    servicio = APIClient()
    servicio.credentials(HTTP_AUTHORIZATION=f"Bearer {firmar('SA-03', scope='alertas:crear', pyme=pyme_a.pk)}")
    assert servicio.post(URL, cuerpo(), format="json").status_code == 401
    assert not Maquina.objects.de(pyme_a).exists()


def test_no_hay_patch_ni_delete_de_maquinas(crear_usuario, cliente_de, pyme_a, maquina_a):
    cliente = cliente_de(crear_usuario(Rol.ADMIN, pyme_a))

    # Sin acción declarada para esos métodos, la puerta por rol deniega antes de despachar (Matriz §6).
    assert cliente.patch(f"/api/v1/maquinas/{maquina_a.pk}/", {"umbral": 0.2}, format="json").status_code in (403, 405)
    assert cliente.delete(f"/api/v1/maquinas/{maquina_a.pk}/").status_code in (403, 405)
    maquina_a.refresh_from_db()
    assert maquina_a.umbral == Decimal("0.70")


def test_en_modo_basico_el_alta_no_necesita_umbral(crear_usuario, cliente_de, pyme_a):
    """ADR 0062: la app freemium no pide umbral; el servidor fija 0.70 y sigue siendo solo lectura."""
    datos = cuerpo()
    datos.pop("umbral")
    cliente = cliente_de(crear_usuario(Rol.ADMIN, pyme_a))

    r = cliente.post(URL, datos, format="json")

    assert r.status_code == 201, r.content
    assert r.json()["umbral"] == "0.70"
    assert Maquina.objects.de(pyme_a).get().umbral == Decimal("0.70")
