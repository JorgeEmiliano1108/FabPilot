"""F2.4 · Solo el Manual aprobado por R-01 entra al índice; un cambio de hash exige reaprobación."""
import pytest
from django.db import connections
from rest_framework import status

from aplicaciones.bitacora.models import Entrada
from aplicaciones.conocimiento import repositorio

URL = "/api/v1/manuales/"


@pytest.fixture(autouse=True)
def tablas_de_conocimiento(db, monkeypatch):
    # En pruebas el alias se refleja en la conexión por defecto (ADR 0044): nunca se contacta a postgres-conocimiento.
    monkeypatch.setattr(repositorio, "ALIAS", "default")
    with connections["default"].cursor() as cursor:
        cursor.execute("CREATE SCHEMA IF NOT EXISTS conocimiento")
        cursor.execute("""CREATE TABLE IF NOT EXISTS conocimiento.documento_de_conocimiento (
            id bigserial PRIMARY KEY, pyme_id integer NOT NULL, marca text NOT NULL DEFAULT '', modelo text NOT NULL DEFAULT '',
            fuente text NOT NULL DEFAULT '', url text NOT NULL DEFAULT '', fecha_verificacion date,
            hash_contenido text NOT NULL DEFAULT '', markdown text NOT NULL DEFAULT '', aprobado boolean NOT NULL DEFAULT false,
            activo boolean NOT NULL DEFAULT true)""")
        cursor.execute("""CREATE TABLE IF NOT EXISTS conocimiento.fragmento_de_conocimiento (
            id bigserial PRIMARY KEY, pyme_id integer NOT NULL, documento_id integer NOT NULL,
            marca text NOT NULL DEFAULT '', modelo text NOT NULL DEFAULT '', pagina integer NOT NULL DEFAULT 0,
            texto text NOT NULL, embedding text, hash_contenido text NOT NULL DEFAULT '', aprobado boolean NOT NULL DEFAULT false)""")
        cursor.execute("DELETE FROM conocimiento.fragmento_de_conocimiento")
        cursor.execute("DELETE FROM conocimiento.documento_de_conocimiento")


def cuerpo(hash_contenido="h1", texto="# Manual\n\nCambiar aceite cada 500 h\n"):
    return {"marca": "Haas", "modelo": "VF-2", "fuente": "Manual Haas", "url": "https://ejemplo.mx/manual.pdf",
            "hash_contenido": hash_contenido, "markdown": texto}


def crear(cliente, datos=None):
    return cliente.post(URL, datos or cuerpo(), format="json")


def test_r01_crea_un_manual_sin_aprobar_y_no_se_puede_buscar(cliente_de, crear_usuario, pyme_a):
    cliente = cliente_de(crear_usuario("R-01", pyme_a))
    r = crear(cliente)
    assert r.status_code == status.HTTP_201_CREATED, r.content
    documento_id = r.json()["id"]
    encontrados = repositorio.buscar(pyme_id=pyme_a.pk, marca="Haas", modelo="VF-2", consulta="aceite")
    assert encontrados == []
    assert repositorio.listar(pyme_id=pyme_a.pk)[0]["aprobado"] is False
    assert documento_id > 0


def test_un_id_no_numerico_es_404_no_500(cliente_de, crear_usuario, pyme_a):
    """DT-103: `int(pk)` sin validar rompía con 500."""
    cliente = cliente_de(crear_usuario("R-01", pyme_a))
    r = cliente.get(f"{URL}abc/")
    assert r.status_code == 404
    assert r["Content-Type"].startswith("application/problem+json")


def test_si_falla_la_bitacora_no_queda_el_manual(cliente_de, crear_usuario, pyme_a, monkeypatch):
    """DT-102: documento, fragmentos y bitácora son una sola unidad."""
    cliente = cliente_de(crear_usuario("R-01", pyme_a))
    monkeypatch.setattr(Entrada.objects, "create", lambda **k: (_ for _ in ()).throw(RuntimeError("fallo")))

    r = crear(cliente)

    assert r.status_code == 500
    assert repositorio.listar(pyme_id=pyme_a.pk) == []


def test_aprobar_indexa_y_deja_entrada_en_bitacora(cliente_de, crear_usuario, pyme_a):
    cliente = cliente_de(crear_usuario("R-01", pyme_a))
    documento_id = crear(cliente).json()["id"]

    r = cliente.post(f"{URL}{documento_id}/aprobar/", {}, format="json")

    assert r.status_code == 200, r.content
    encontrados = repositorio.buscar(pyme_id=pyme_a.pk, marca="Haas", modelo="VF-2", consulta="aceite")
    assert len(encontrados) == 1 and encontrados[0]["fuente"] == "Manual Haas" and encontrados[0]["pagina"] == 1
    assert Entrada.objects.de(pyme_a).filter(accion="aprobar manual").exists()


def test_rechazar_desindexa(cliente_de, crear_usuario, pyme_a):
    cliente = cliente_de(crear_usuario("R-01", pyme_a))
    documento_id = crear(cliente).json()["id"]
    cliente.post(f"{URL}{documento_id}/aprobar/", {}, format="json")

    assert cliente.post(f"{URL}{documento_id}/rechazar/", {}, format="json").status_code == 200

    assert repositorio.buscar(pyme_id=pyme_a.pk, marca="Haas", modelo="VF-2", consulta="aceite") == []


def test_un_hash_nuevo_crea_otra_version_y_al_aprobarla_desindexa_la_anterior(cliente_de, crear_usuario, pyme_a):
    cliente = cliente_de(crear_usuario("R-01", pyme_a))
    anterior = crear(cliente).json()["id"]
    cliente.post(f"{URL}{anterior}/aprobar/", {}, format="json")

    nueva = crear(cliente, cuerpo(hash_contenido="h2", texto="# Manual\n\nCambiar aceite cada 1000 h\n")).json()["id"]

    assert nueva != anterior
    assert repositorio.listar(pyme_id=pyme_a.pk)[1]["aprobado"] is False
    cliente.post(f"{URL}{nueva}/aprobar/", {}, format="json")
    encontrados = repositorio.buscar(pyme_id=pyme_a.pk, marca="Haas", modelo="VF-2", consulta="aceite")
    assert [f["documento_id"] for f in encontrados] == [nueva]


def test_r01_puede_previsualizar_el_markdown_antes_de_aprobar(cliente_de, crear_usuario, pyme_a):
    cliente = cliente_de(crear_usuario("R-01", pyme_a))
    documento_id = crear(cliente).json()["id"]

    r = cliente.get(f"{URL}{documento_id}/")

    assert r.status_code == 200 and "Cambiar aceite" in r.json()["markdown"]
    assert r.json()["aprobado"] is False


def test_r04_no_puede_aprobar_ni_crear(cliente_de, crear_usuario, pyme_a):
    cliente = cliente_de(crear_usuario("R-04", pyme_a))
    assert crear(cliente).status_code == 403
    assert cliente.post(f"{URL}999999/aprobar/", {}, format="json").status_code == 403


def test_un_manual_de_otra_pyme_no_se_puede_tocar(cliente_de, crear_usuario, pyme_a, pyme_b):
    de_a = cliente_de(crear_usuario("R-01", pyme_a))
    documento_id = crear(de_a).json()["id"]
    de_b = cliente_de(crear_usuario("R-01", pyme_b, email="otra@prueba.mx"))

    assert de_b.post(f"{URL}{documento_id}/aprobar/", {}, format="json").status_code == 404
    assert repositorio.listar(pyme_id=pyme_a.pk)[0]["aprobado"] is False
