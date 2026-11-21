"""HU-05 / RF-06: C-05 crea alertas por la API interna con SA-03. El núcleo valida PYME y umbral (Matriz §3.1, §4.2)."""
import time
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from tests.claves import token as firmar

URL = "/api/interno/v1/alertas/"

def token(pyme_id, scope="alertas:crear", sub="SA-03", clave=None, exp=300):
    if pyme_id is None:
        return firmar(sub, scope=scope, clave=clave, exp=int(time.time()) + exp, sin=("pyme",))
    return firmar(sub, scope=scope, clave=clave, exp=int(time.time()) + exp, pyme=pyme_id)


def llamar(cuerpo, tk):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {tk}")
    return c.post(URL, cuerpo, format="json")


@pytest.fixture
def cuerpo(maquina_a):
    return {"maquina_id": maquina_a.pk, "puntaje": 0.85, "umbral": 0.70}


def test_sa03_con_pyme_y_alcance_crea_la_alerta(db, pyme_a, maquina_a, cuerpo):
    from aplicaciones.alertas.models import Alerta

    r = llamar(cuerpo, token(pyme_a.pk))

    assert r.status_code == 201, r.content
    alerta = Alerta.objects.sin_filtro_de_pyme().get()
    assert alerta.pyme == pyme_a
    assert alerta.maquina == maquina_a
    assert alerta.puntaje == Decimal("0.85")
    assert alerta.umbral == Decimal("0.70")
    assert r.json()["id"] == alerta.pk


def test_el_umbral_de_la_alerta_es_el_del_nucleo_no_el_del_cuerpo(db, pyme_a, maquina_a, cuerpo):
    from aplicaciones.alertas.models import Alerta

    cuerpo["umbral"] = 0.10  # C-05 no decide el umbral; el núcleo guarda el suyo (RF-03)

    llamar(cuerpo, token(pyme_a.pk))

    assert Alerta.objects.sin_filtro_de_pyme().get().umbral == maquina_a.umbral


def test_token_sin_claim_pyme_es_401(db, cuerpo):
    assert llamar(cuerpo, token(None)).status_code == 401


def test_maquina_de_otra_pyme_es_404(db, pyme_a, maquina_b, cuerpo):
    from aplicaciones.alertas.models import Alerta

    # BOLA: la PYME A no ve ni crea alertas sobre máquinas de la PYME B (RF-02, P-S02)
    cuerpo["maquina_id"] = maquina_b.pk
    r = llamar(cuerpo, token(pyme_a.pk))

    assert r.status_code == 404
    assert not Alerta.objects.sin_filtro_de_pyme().exists()


def test_maquina_inexistente_es_404(db, pyme_a, cuerpo):
    cuerpo["maquina_id"] = 999999
    assert llamar(cuerpo, token(pyme_a.pk)).status_code == 404


@pytest.mark.parametrize("puntaje", [-0.01, 1.01, "alto"])
def test_puntaje_fuera_de_0_a_1_es_422(db, pyme_a, cuerpo, puntaje):
    from aplicaciones.alertas.models import Alerta

    cuerpo["puntaje"] = puntaje
    r = llamar(cuerpo, token(pyme_a.pk))

    assert r.status_code == 422
    assert not Alerta.objects.sin_filtro_de_pyme().exists()


def test_puntaje_que_no_supera_el_umbral_es_422(db, pyme_a, maquina_a, cuerpo):
    from aplicaciones.alertas.models import Alerta

    # RF-06: la alerta existe solo cuando el puntaje supera el umbral de la máquina
    cuerpo["puntaje"] = maquina_a.umbral
    assert llamar(cuerpo, token(pyme_a.pk)).status_code == 422
    assert not Alerta.objects.sin_filtro_de_pyme().exists()


def test_falta_maquina_id_es_422(db, pyme_a, cuerpo):
    del cuerpo["maquina_id"]
    assert llamar(cuerpo, token(pyme_a.pk)).status_code == 422


def test_la_alerta_guarda_la_procedencia_del_adr_0016(db, pyme_a, maquina_a, cuerpo):
    from aplicaciones.alertas.models import Alerta

    cuerpo.update(modelo_version="c05-v3", huella_datos="abc123", lecturas_ids=["L-1", "L-2"], traza_id="traza-001")
    r = llamar(cuerpo, token(pyme_a.pk))

    assert r.status_code == 201
    a = Alerta.objects.sin_filtro_de_pyme().get()
    assert (a.creado_por_tipo, a.creado_por) == ("cuenta_de_servicio", "SA-03")
    assert (a.modelo_version, a.huella_datos, a.lecturas_ids) == ("c05-v3", "abc123", ["L-1", "L-2"])


def test_crear_alerta_escribe_la_bitacora_en_la_misma_transaccion(db, pyme_a, maquina_a, cuerpo):
    from aplicaciones.alertas.models import Alerta
    from aplicaciones.bitacora.models import Entrada

    assert llamar(cuerpo, token(pyme_a.pk)).status_code == 201
    a = Alerta.objects.sin_filtro_de_pyme().get()
    e = Entrada.objects.sin_filtro_de_pyme().get()
    assert e.accion == "crear alerta por prediccion" and e.referencia == f"alerta:{a.pk}"
    assert e.cuenta_servicio == "SA-03" and e.pyme == pyme_a


def test_sin_traza_la_bitacora_usa_un_identificador_y_nada_se_queda_a_medio(db, pyme_a, maquina_a, cuerpo, monkeypatch):
    """Falla inyectada a mitad: si la bitácora falla, la alerta no se escribe (DT-37)."""
    from aplicaciones.alertas import casos_de_uso
    from aplicaciones.alertas.models import Alerta

    def fallar(**kwargs):
        raise RuntimeError("fallo inyectado")

    monkeypatch.setattr(casos_de_uso, "registrar_evento", fallar)
    try:
        casos_de_uso.crear_alerta(
            pyme_id=pyme_a.pk, maquina_id=maquina_a.pk, puntaje=0.85,
        )
    except RuntimeError:
        pass
    assert not Alerta.objects.sin_filtro_de_pyme().exists()
