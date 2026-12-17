"""S1 · Ingesta web bajo demanda: allowlist, worker, vista previa y aprobación humana."""
import pytest
from django.db import connections
from nucleo_comun.roles import Rol
from rest_framework import status

from aplicaciones.bitacora.models import Entrada
from aplicaciones.conocimiento import repositorio
from aplicaciones.conocimiento.fuentes import url_aceptable
from aplicaciones.conocimiento.models import IngestaDeManual
from aplicaciones.conocimiento.servicio import procesar_ingesta

URL = "/api/v1/ingestas/"
HOST = "manuales.ejemplo.mx"


@pytest.fixture(autouse=True)
def tablas_de_conocimiento(db, monkeypatch, settings):
    monkeypatch.setattr(repositorio, "ALIAS", "default")
    monkeypatch.setenv("MANUALES_HOSTS_PERMITIDOS", HOST)
    settings.INGESTA_HABILITADA = True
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


def url_valida(path="/haas/vf2"):
    return f"https://{HOST}{path}"


def extraer_falso(_url):
    return {
        "markdown": "# Manual VF-2 p.14\n\nCambiar aceite cada 500 h\n",
        "fuente": "Manual VF-2 (sintético)",
        "url": url_valida(),
        "hash_contenido": "h-s1",
        "paginas": 1,
        "advertencias": [],
        "metadatos": {"tipo": "html", "robots": "permitido"},
    }


def test_url_aceptable_rechaza_esquema_credenciales_y_consulta():
    permitidos = {HOST}
    assert url_aceptable(url_valida(), permitidos)[0] is True
    assert url_aceptable(f"http://{HOST}/manual", permitidos) == (False, "esquema_no_permitido")
    assert url_aceptable(f"https://usuario:clave@{HOST}/manual", permitidos) == (False, "credenciales_no_permitidas")
    assert url_aceptable(f"https://{HOST}/manual?token=abc", permitidos) == (False, "consulta_no_permitida")
    assert url_aceptable("https://otro.mx/manual", permitidos) == (False, "host_no_permitido")
    assert url_aceptable(f"https://{HOST}:8443/manual", permitidos) == (False, "puerto_no_permitido")


def test_r01_encola_y_el_worker_deja_la_vista_previa_sin_aprobar(cliente_de, crear_usuario, pyme_a):
    cliente = cliente_de(crear_usuario("R-01", pyme_a))
    r = cliente.post(URL, {"url": url_valida(), "marca": "Haas", "modelo": "VF-2"}, format="json")

    assert r.status_code == status.HTTP_202_ACCEPTED, r.content
    ingesta_id = r.json()["id"]
    assert r.json()["estado"] == IngestaDeManual.Estado.EN_COLA
    assert IngestaDeManual.objects.de(pyme_a).get(pk=ingesta_id).solicitado_por.rol == Rol.ADMIN

    procesar_ingesta(IngestaDeManual.objects.de(pyme_a).get(pk=ingesta_id), extraer=extraer_falso)

    vista = cliente.get(f"{URL}{ingesta_id}/vista-previa/")
    assert vista.status_code == 200 and "Cambiar aceite" in vista.json()["markdown"]
    assert vista.json()["estado"] == IngestaDeManual.Estado.PENDIENTE
    documento = repositorio.listar(pyme_id=pyme_a.pk)[0]
    assert documento["aprobado"] is False and repositorio.buscar(
        pyme_id=pyme_a.pk, marca="Haas", modelo="VF-2", consulta="aceite") == []
    assert Entrada.objects.de(pyme_a).filter(accion="ingestar manual").exists()


def test_ingesta_deshabilitada_es_503_en_problem_json(cliente_de, crear_usuario, pyme_a, settings):
    settings.INGESTA_HABILITADA = False
    r = cliente_de(crear_usuario("R-01", pyme_a)).post(
        URL, {"url": url_valida(), "marca": "Haas", "modelo": "VF-2"}, format="json")
    assert r.status_code == 503
    assert r["Content-Type"].startswith("application/problem+json"), r["Content-Type"]


def test_host_fuera_de_la_allowlist_no_se_encola(cliente_de, crear_usuario, pyme_a):
    cliente = cliente_de(crear_usuario("R-01", pyme_a))
    r = cliente.post(URL, {"url": "https://otro.mx/manual", "marca": "Haas", "modelo": "VF-2"}, format="json")
    assert r.status_code == 400
    assert r["Content-Type"].startswith("application/problem+json"), r["Content-Type"]
    assert "allowlist" in r.json()["detail"]
    assert IngestaDeManual.objects.de(pyme_a).count() == 0


def test_r04_no_puede_encolar_y_otra_pyme_no_ve_la_ingesta(cliente_de, crear_usuario, pyme_a, pyme_b):
    tecnico = cliente_de(crear_usuario("R-04", pyme_a))
    assert tecnico.post(URL, {"url": url_valida(), "marca": "Haas", "modelo": "VF-2"}, format="json").status_code == 403

    admin_a = cliente_de(crear_usuario("R-01", pyme_a))
    ingesta_id = admin_a.post(URL, {"url": url_valida(), "marca": "Haas", "modelo": "VF-2"}, format="json").json()["id"]
    admin_b = cliente_de(crear_usuario("R-01", pyme_b, email="otra@prueba.mx"))
    assert admin_b.get(f"{URL}{ingesta_id}/vista-previa/").status_code == 404


def test_un_fallo_de_extraccion_queda_registrado_y_no_crea_manual(cliente_de, crear_usuario, pyme_a):
    cliente = cliente_de(crear_usuario("R-01", pyme_a))
    ingesta_id = cliente.post(URL, {"url": url_valida(), "marca": "Haas", "modelo": "VF-2"}, format="json").json()["id"]

    def fallar(_url):
        raise RuntimeError("host caído")

    procesar_ingesta(IngestaDeManual.objects.de(pyme_a).get(pk=ingesta_id), extraer=fallar)

    ingesta = IngestaDeManual.objects.de(pyme_a).get(pk=ingesta_id)
    assert ingesta.estado == IngestaDeManual.Estado.FALLIDA
    assert ingesta.error_codigo == "extraccion_fallida"
    assert repositorio.listar(pyme_id=pyme_a.pk) == []
