"""RNF-06 / LLM02: C-04 necesita los nombres de la PYME para enmascararlos antes de enviar datos.

La fuente es C-03 y la PYME sale del token firmado, nunca del cuerpo (Matriz §6).
"""
from rest_framework.test import APIClient

from aplicaciones.cuentas.models import Usuario
from tests.claves import token as firmar


def _cliente(pyme_id, cuenta="SA-02", alcance="personas:leer"):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {firmar(cuenta, scope=alcance, pyme=pyme_id)}")
    return c


def test_sa02_lee_solo_los_nombres_de_su_pyme_y_nunca_los_correos(pyme_a, pyme_b):
    Usuario.objects.create_user(email="marco@prueba.mx", password="x", nombre="Marco Díaz", rol="R-04", pyme=pyme_a)
    Usuario.objects.create_user(email="ana@prueba.mx", password="x", nombre="Ana López", rol="R-01", pyme=pyme_a)
    Usuario.objects.create_user(email="ajena@prueba.mx", password="x", nombre="Ajena Pérez", rol="R-04", pyme=pyme_b)

    r = _cliente(pyme_a.pk).get("/api/interno/v1/personas/")

    assert r.status_code == 200
    assert r.json() == {"nombres": ["Ana López", "Marco Díaz"]}
    assert "@" not in r.text


def test_otra_cuenta_de_servicio_o_otra_pyme_no_lee_los_nombres(pyme_a, pyme_b):
    Usuario.objects.create_user(email="marco@prueba.mx", password="x", nombre="Marco Díaz", rol="R-04", pyme=pyme_a)

    assert _cliente(pyme_a.pk, cuenta="SA-03").get("/api/interno/v1/personas/").status_code == 403
    r = _cliente(pyme_b.pk).get("/api/interno/v1/personas/")
    assert r.status_code == 200 and r.json() == {"nombres": []}
