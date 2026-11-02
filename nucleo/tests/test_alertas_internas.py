"""HU-05 / RF-06: C-05 crea alertas por la API interna con SA-03. El núcleo valida PYME y umbral (Matriz §3.1, §4.2)."""
import time
from decimal import Decimal

import jwt
import pytest
from django.conf import settings
from rest_framework.test import APIClient

URL = "/api/interno/v1/alertas/"

# DT-02: la app `alertas` aún no existe (RF-06). El import vive en el cuerpo de cada prueba que lo
# necesita, para que el fallo aparezca como XFAIL y no como error de recolección. strict=True: al
# implementarla, la prueba pasa a XPASS, que cuenta como fallo, y hay que quitar la marca.
XFAIL_DT02 = pytest.mark.xfail(strict=True, reason="DT-02: aplicaciones.alertas no existe (RF-06, SA-03)")


def token(pyme_id, scope="alertas:crear", sub="SA-03", clave=None, exp=300):
    datos = {"sub": sub, "scope": scope, "exp": int(time.time()) + exp}
    if pyme_id is not None:
        datos["pyme"] = pyme_id
    return jwt.encode(datos, clave or settings.CLAVES_SERVICIO["SA-03"], algorithm="HS256")


def llamar(cuerpo, tk):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {tk}")
    return c.post(URL, cuerpo, format="json")


@pytest.fixture
def cuerpo(maquina_a):
    return {"maquina_id": maquina_a.pk, "puntaje": 0.85, "umbral": 0.70}


@XFAIL_DT02
def test_sa03_con_pyme_y_alcance_crea_la_alerta(db, pyme_a, maquina_a, cuerpo):
    from aplicaciones.alertas.models import Alerta

    r = llamar(cuerpo, token(pyme_a.pk))

    assert r.status_code == 201, r.content
    alerta = Alerta.objects.get()
    assert alerta.pyme == pyme_a
    assert alerta.maquina == maquina_a
    assert alerta.puntaje == Decimal("0.85")
    assert alerta.umbral == Decimal("0.70")
    assert r.json()["id"] == alerta.pk


@XFAIL_DT02
def test_el_umbral_de_la_alerta_es_el_del_nucleo_no_el_del_cuerpo(db, pyme_a, maquina_a, cuerpo):
    from aplicaciones.alertas.models import Alerta

    cuerpo["umbral"] = 0.10  # C-05 no decide el umbral; el núcleo guarda el suyo (RF-03)

    llamar(cuerpo, token(pyme_a.pk))

    assert Alerta.objects.get().umbral == maquina_a.umbral


def test_token_sin_claim_pyme_es_401(db, cuerpo):
    assert llamar(cuerpo, token(None)).status_code == 401


@XFAIL_DT02
def test_maquina_de_otra_pyme_es_404(db, pyme_a, maquina_b, cuerpo):
    from aplicaciones.alertas.models import Alerta

    # BOLA: la PYME A no ve ni crea alertas sobre máquinas de la PYME B (RF-02, P-S02)
    cuerpo["maquina_id"] = maquina_b.pk
    r = llamar(cuerpo, token(pyme_a.pk))

    assert r.status_code == 404
    assert not Alerta.objects.exists()


@XFAIL_DT02
def test_maquina_inexistente_es_404(db, pyme_a, cuerpo):
    cuerpo["maquina_id"] = 999999
    assert llamar(cuerpo, token(pyme_a.pk)).status_code == 404


@XFAIL_DT02
@pytest.mark.parametrize("puntaje", [-0.01, 1.01, "alto"])
def test_puntaje_fuera_de_0_a_1_es_422(db, pyme_a, cuerpo, puntaje):
    from aplicaciones.alertas.models import Alerta

    cuerpo["puntaje"] = puntaje
    r = llamar(cuerpo, token(pyme_a.pk))

    assert r.status_code == 422
    assert not Alerta.objects.exists()


@XFAIL_DT02
def test_puntaje_que_no_supera_el_umbral_es_422(db, pyme_a, maquina_a, cuerpo):
    from aplicaciones.alertas.models import Alerta

    # RF-06: la alerta existe solo cuando el puntaje supera el umbral de la máquina
    cuerpo["puntaje"] = maquina_a.umbral
    assert llamar(cuerpo, token(pyme_a.pk)).status_code == 422
    assert not Alerta.objects.exists()


@XFAIL_DT02
def test_falta_maquina_id_es_422(db, pyme_a, cuerpo):
    del cuerpo["maquina_id"]
    assert llamar(cuerpo, token(pyme_a.pk)).status_code == 422
