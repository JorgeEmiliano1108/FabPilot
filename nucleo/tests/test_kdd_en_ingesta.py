"""S3 · Tareas extraídas, revisables y consultables antes de aprobar el Manual."""
import pytest
from django.db import connections

from aplicaciones.componentes.models import FichaDeModelo
from aplicaciones.conocimiento import repositorio
from aplicaciones.conocimiento.models import IngestaDeManual

URL = "/api/v1/ingestas/"
MANUAL_URL = "/api/v1/manuales/"
HOST = "manuales.ejemplo.mx"
MARKDOWN = """<!-- pagina: 14 -->
Cambiar aceite del husillo cada 500 horas.
Revisar el filtro cada 6 meses.

<!-- pagina: 15 -->
Verificar la temperatura diariamente.
"""
TAREAS = [
    {"tarea": "Cambiar aceite del husillo", "como": "Drenar y cargar 2 L", "cada_cuanto": "500 horas",
     "unidad": "horas", "pagina": 14, "confianza": 0.9, "texto": "Cambiar aceite del husillo cada 500 horas.",
     "confirmada": False},
    {"tarea": "Revisar el filtro", "como": "", "cada_cuanto": "6 meses", "unidad": "meses",
     "pagina": 14, "confianza": 0.9, "texto": "Revisar el filtro cada 6 meses.", "confirmada": False},
]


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


def extraer_falso(_url):
    return {
        "markdown": MARKDOWN, "fuente": "Manual VF-2", "url": f"https://{HOST}/vf2.md",
        "hash_contenido": "s3", "paginas": 2, "advertencias": [], "tareas_extraidas": TAREAS,
        "metadatos": {"tipo": "markdown", "marca": "Haas", "modelo": "VF-2"},
    }


def ingesta_lista(cliente, pyme):
    r = cliente.post(URL, {"url": f"https://{HOST}/vf2.md", "marca": "Haas", "modelo": "VF-2"}, format="json")
    from aplicaciones.conocimiento.servicio import procesar_ingesta
    ingesta = IngestaDeManual.objects.de(pyme).get(pk=r.json()["id"])
    return ingesta, procesar_ingesta(ingesta, extraer=extraer_falso)


def test_las_tareas_llegan_sin_confirmar_y_r01_puede_editarlas(cliente_de, crear_usuario, pyme_a):
    cliente = cliente_de(crear_usuario("R-01", pyme_a))
    ingesta, _ = ingesta_lista(cliente, pyme_a)

    r = cliente.get(f"{URL}{ingesta.pk}/tareas/")
    assert r.status_code == 200 and len(r.json()) == 2 and r.json()[0]["confirmada"] is False

    tareas = r.json()
    tareas[0]["confirmada"] = True
    tareas[0]["como"] = "Drenar y cargar 3 L"
    r = cliente.patch(f"{URL}{ingesta.pk}/tareas/", {"tareas": tareas}, format="json")
    assert r.status_code == 200 and r.json()[0]["confirmada"] is True
    assert IngestaDeManual.objects.de(pyme_a).get(pk=ingesta.pk).tareas[0]["como"] == "Drenar y cargar 3 L"


def test_si_falla_la_bitacora_las_tareas_no_cambian(cliente_de, crear_usuario, pyme_a, monkeypatch):
    """DT-37: editar las tareas y su entrada de bitácora son una sola unidad."""
    from aplicaciones.bitacora.models import Entrada
    cliente = cliente_de(crear_usuario("R-01", pyme_a))
    cliente.raise_request_exception = False
    ingesta, _ = ingesta_lista(cliente, pyme_a)
    antes = cliente.get(f"{URL}{ingesta.pk}/tareas/").json()
    editadas = [{**t, "como": "Cambio que no debe quedar"} for t in antes]
    monkeypatch.setattr(Entrada.objects, "create", lambda **k: (_ for _ in ()).throw(RuntimeError("fallo")))

    r = cliente.patch(f"{URL}{ingesta.pk}/tareas/", {"tareas": editadas}, format="json")

    assert r.status_code == 500
    assert IngestaDeManual.objects.de(pyme_a).get(pk=ingesta.pk).tareas == antes


def test_una_lista_gigante_de_tareas_es_400(cliente_de, crear_usuario, pyme_a):
    """DT-103: la lista de tareas tiene tope; un cuerpo enorme no llega al modelo."""
    cliente = cliente_de(crear_usuario("R-01", pyme_a))
    ingesta, _ = ingesta_lista(cliente, pyme_a)
    tarea = {"tarea": "Revisar", "cada_cuanto": "1 mes"}
    r = cliente.patch(f"{URL}{ingesta.pk}/tareas/", {"tareas": [tarea] * 51}, format="json")
    assert r.status_code == 400


def test_r04_y_otra_pyme_no_pueden_editar_las_tareas(cliente_de, crear_usuario, pyme_a, pyme_b):
    cliente = cliente_de(crear_usuario("R-01", pyme_a))
    ingesta, _ = ingesta_lista(cliente, pyme_a)
    tareas = cliente.get(f"{URL}{ingesta.pk}/tareas/").json()

    tecnico = cliente_de(crear_usuario("R-04", pyme_a))
    assert tecnico.patch(f"{URL}{ingesta.pk}/tareas/", {"tareas": tareas}, format="json").status_code == 403
    otra = cliente_de(crear_usuario("R-01", pyme_b, email="otra@prueba.mx"))
    assert otra.patch(f"{URL}{ingesta.pk}/tareas/", {"tareas": tareas}, format="json").status_code == 404


def test_no_se_editan_tareas_de_una_ingesta_ya_aprobada(cliente_de, crear_usuario, pyme_a):
    cliente = cliente_de(crear_usuario("R-01", pyme_a))
    ingesta, _ = ingesta_lista(cliente, pyme_a)
    tareas = cliente.get(f"{URL}{ingesta.pk}/tareas/").json()
    IngestaDeManual.objects.de(pyme_a).filter(pk=ingesta.pk).update(estado=IngestaDeManual.Estado.APROBADA)
    r = cliente.patch(f"{URL}{ingesta.pk}/tareas/", {"tareas": tareas}, format="json")
    assert r.status_code == 409
    assert r["Content-Type"].startswith("application/problem+json"), r["Content-Type"]


def test_al_aprobar_el_manual_solo_entran_las_tareas_confirmadas(cliente_de, crear_usuario, pyme_a):
    cliente = cliente_de(crear_usuario("R-01", pyme_a))
    ingesta, _ = ingesta_lista(cliente, pyme_a)
    tareas = cliente.get(f"{URL}{ingesta.pk}/tareas/").json()
    tareas[0]["confirmada"] = True
    cliente.patch(f"{URL}{ingesta.pk}/tareas/", {"tareas": tareas}, format="json")

    r = cliente.post(f"{MANUAL_URL}{ingesta.documento_id}/aprobar/", {}, format="json")
    assert r.status_code == 200, r.content

    ficha = FichaDeModelo.objects.de(pyme_a).get(marca="Haas", modelo="VF-2")
    assert ficha.aprobado is True and len(ficha.mantenimiento) == 1
    assert ficha.mantenimiento[0]["tarea"] == "Cambiar aceite del husillo"
    assert ficha.mantenimiento[0]["meses"] is None
    assert f"M-{ingesta.documento_id}#p14" in ficha.mantenimiento[0]["fuente"]
    assert IngestaDeManual.objects.de(pyme_a).get(pk=ingesta.pk).estado == IngestaDeManual.Estado.APROBADA


def test_consultar_el_borrador_devuelve_cita_i_y_no_aprueba(cliente_de, crear_usuario, pyme_a):
    cliente = cliente_de(crear_usuario("R-01", pyme_a))
    ingesta, _ = ingesta_lista(cliente, pyme_a)

    r = cliente.post(f"{URL}{ingesta.pk}/consultar/", {"pregunta": "¿cada cuánto se cambia el aceite?"}, format="json")
    assert r.status_code == 200, r.content
    datos = r.json()
    assert datos["citas"] == [f"I-{ingesta.pk}#s1"]
    assert "no aprobado" in datos["respuesta"].lower() and "500 horas" in datos["respuesta"]
    assert all(not c.startswith("M-") for c in datos["citas"])

    sin = cliente.post(f"{URL}{ingesta.pk}/consultar/", {"pregunta": "¿cuál es el precio?"}, format="json")
    assert sin.status_code == 200 and sin.json()["estado"] == "sin_evidencia" and sin.json()["citas"] == []


def test_r04_no_puede_consultar_el_borrador(cliente_de, crear_usuario, pyme_a):
    cliente = cliente_de(crear_usuario("R-01", pyme_a))
    ingesta, _ = ingesta_lista(cliente, pyme_a)
    tecnico = cliente_de(crear_usuario("R-04", pyme_a))
    assert tecnico.post(f"{URL}{ingesta.pk}/consultar/", {"pregunta": "aceite"}, format="json").status_code == 403
