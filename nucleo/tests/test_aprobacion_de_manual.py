"""F2.4 · R-01 decide sobre un Manual a través de C-03. Lo que C-10 hace con sus datos se prueba en el servicio."""
import pytest
from rest_framework import status

from aplicaciones.bitacora.models import Entrada

URL = "/api/v1/manuales/"


def cuerpo(texto="# Manual\n\nCambiar aceite cada 500 h\n"):
    return {"marca": "Haas", "modelo": "VF-2", "fuente": "Manual Haas", "url": "https://ejemplo.mx/manual.pdf",
            "hash_contenido": "h1", "markdown": texto}


@pytest.fixture()
def r01(cliente_de, crear_usuario, pyme_a, c10):
    return cliente_de(crear_usuario("R-01", pyme_a))


def crear(cliente):
    r = cliente.post(URL, cuerpo(), format="json")
    assert r.status_code == status.HTTP_201_CREATED, r.content
    return r.json()["id"]


def test_r01_crea_un_manual_sin_aprobar_y_lo_previsualiza(r01, c10, pyme_a):
    documento_id = crear(r01)
    assert c10.documentos[documento_id]["pyme_id"] == pyme_a.pk
    r = r01.get(f"{URL}{documento_id}/")
    assert r.status_code == 200 and "Cambiar aceite" in r.json()["markdown"] and r.json()["aprobado"] is False
    assert Entrada.objects.de(pyme_a).filter(accion="crear manual").exists()


def test_aprobar_y_rechazar_llegan_a_c10_y_quedan_en_bitacora(r01, c10, pyme_a):
    documento_id = crear(r01)
    assert r01.post(f"{URL}{documento_id}/aprobar/", {}, format="json").status_code == 200
    assert c10.documentos[documento_id]["aprobado"] is True
    assert r01.post(f"{URL}{documento_id}/rechazar/", {}, format="json").status_code == 200
    assert c10.documentos[documento_id]["aprobado"] is False
    assert Entrada.objects.de(pyme_a).filter(accion__in=["aprobar manual", "rechazar manual"]).count() == 2


def test_un_id_no_numerico_es_404_no_500(r01):
    """DT-103: `int(pk)` sin validar rompía con 500."""
    r = r01.get(f"{URL}abc/")
    assert r.status_code == 404
    assert r["Content-Type"].startswith("application/problem+json")


@pytest.mark.parametrize("metodo,ruta", [("get", "999/"), ("post", "999/aprobar/"), ("post", "999/rechazar/")])
def test_un_manual_que_c10_no_tiene_es_404_y_no_deja_rastro(r01, pyme_a, metodo, ruta):
    assert getattr(r01, metodo)(URL + ruta).status_code == 404
    assert not Entrada.objects.de(pyme_a).exists()


def test_el_manual_de_otra_pyme_es_404(r01, c10, cliente_de, crear_usuario, pyme_b):
    documento_id = crear(r01)
    de_b = cliente_de(crear_usuario("R-01", pyme_b, email="otra@prueba.mx"))
    assert de_b.post(f"{URL}{documento_id}/aprobar/", {}, format="json").status_code == 404
    assert c10.documentos[documento_id]["aprobado"] is False


@pytest.mark.parametrize("de_c10,esperado", [(409, 409), (422, 422), (500, 503)])
def test_un_error_de_c10_se_traduce_y_no_deja_bitacora(r01, c10, pyme_a, de_c10, esperado):
    documento_id = crear(r01)
    c10.falla = de_c10
    r = r01.post(f"{URL}{documento_id}/aprobar/", {}, format="json")
    assert r.status_code == esperado and r["Content-Type"].startswith("application/problem+json")
    assert not Entrada.objects.de(pyme_a).filter(accion="aprobar manual").exists()


def test_sin_url_de_c10_el_conocimiento_responde_503(cliente_de, crear_usuario, pyme_a, monkeypatch):
    from aplicaciones.conocimiento import repositorio
    monkeypatch.setattr(repositorio, "_URL", "")
    assert cliente_de(crear_usuario("R-01", pyme_a)).get(URL).status_code == 503


@pytest.mark.parametrize("accion", ["aprobar", "rechazar"])
def test_si_falla_la_bitacora_c10_no_cambia(r01, c10, monkeypatch, accion):
    """DT-102: la llamada que no se puede deshacer va al final."""
    documento_id = crear(r01)
    c10.documentos[documento_id]["aprobado"] = accion == "rechazar"
    monkeypatch.setattr(Entrada.objects, "create", lambda **k: (_ for _ in ()).throw(RuntimeError("fallo")))

    assert r01.post(f"{URL}{documento_id}/{accion}/", {}, format="json").status_code == 500

    assert c10.documentos[documento_id]["aprobado"] is (accion == "rechazar")


def test_r04_no_puede_aprobar_ni_crear(cliente_de, crear_usuario, pyme_a, c10):
    cliente = cliente_de(crear_usuario("R-04", pyme_a))
    assert cliente.post(URL, cuerpo(), format="json").status_code == 403
    assert cliente.post(f"{URL}1/aprobar/", {}, format="json").status_code == 403
    assert c10.llamadas == []
