"""ADR 0014/0055: SA-03 necesita saber qué máquinas evaluar y con qué umbral (WP-04)."""
import time

from rest_framework.test import APIClient

from tests.claves import token as firmar

URL = "/api/interno/v1/maquinas/"


def token(pyme_id, scope="maquinas:leer:todas", sub="SA-03"):
    return firmar(sub, scope=scope, pyme=pyme_id, exp=int(time.time()) + 300)


def llamar(tk):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {tk}")
    return c.get(URL)


def test_sa03_lista_maquinas_y_umbrales_de_todas_las_pymes(db, pyme_a, pyme_b, maquina_a, maquina_b):
    r = llamar(token(pyme_a.pk))

    assert r.status_code == 200, r.content
    maquinas = r.json()["maquinas"]
    por_id = {m["maquina_id"]: m for m in maquinas}
    assert maquina_a.pk in por_id and maquina_b.pk in por_id
    assert por_id[maquina_a.pk]["pyme_id"] == pyme_a.pk
    assert por_id[maquina_b.pk]["pyme_id"] == pyme_b.pk
    assert por_id[maquina_a.pk]["umbral"] == float(maquina_a.umbral)
    # Sin PII: solo identificadores y el umbral que C-05 necesita para decidir.
    assert all(set(m) == {"pyme_id", "maquina_id", "umbral"} for m in maquinas)


def test_otro_alcance_se_deniega(db, pyme_a):
    assert llamar(token(pyme_a.pk, scope="alertas:crear")).status_code == 403


def test_otra_cuenta_se_deniega(db, pyme_a):
    assert llamar(token(pyme_a.pk, sub="SA-02")).status_code == 403


def test_token_sin_pyme_se_rechaza(db):
    tk = firmar("SA-03", scope="maquinas:leer:todas", exp=int(time.time()) + 300, sin=("pyme",))
    assert llamar(tk).status_code == 401
