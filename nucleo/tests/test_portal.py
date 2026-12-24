"""Portal público en `/` (ADR 0067): presenta FabPilot y ofrece el APK, sin sesión, sin guiones ni recursos de terceros."""
import re

import pytest
from django.contrib.staticfiles import finders


@pytest.fixture
def respuesta(client):
    return client.get("/")


@pytest.fixture
def pagina(respuesta):
    return respuesta.content.decode()


def test_se_sirve_sin_sesion(respuesta):
    assert respuesta.status_code == 200
    assert respuesta["Content-Type"].startswith("text/html")
    assert not respuesta.cookies


@pytest.mark.parametrize("seccion", ["descarga", "mision", "vision", "objetivos", "quienes-somos", "contacto"])
def test_cada_seccion_existe_y_se_puede_saltar_a_ella(pagina, seccion):
    assert f'id="{seccion}"' in pagina
    assert f'href="#{seccion}"' in pagina


def test_el_enlace_la_version_y_la_huella_son_de_la_misma_publicacion(pagina):
    enlace = re.search(r"releases/download/v([\d.]+)/fabpilot\.apk", pagina)
    assert enlace, "la descarga apunta a una versión concreta, no a `latest`"
    assert f"Versión {enlace[1]}" in pagina
    assert re.search(r"\b[0-9a-f]{64}\b", pagina)


def test_dice_que_es_de_prueba_y_de_donde_salen_las_lecturas(pagina):
    assert "app de prueba" in pagina
    assert "simulador" in pagina


def test_no_ejecuta_guiones_ni_carga_recursos_de_terceros(respuesta, pagina):
    assert "<script" not in pagina
    assert not re.findall(r'(?:src|<link[^>]*href)="(?:https?:)?//', pagina)
    politica = respuesta["Content-Security-Policy"]
    for regla in ("default-src 'none'", "style-src 'self'", "base-uri 'none'", "form-action 'none'", "frame-ancestors 'none'"):
        assert regla in politica


def test_la_hoja_de_estilos_existe_y_respeta_el_tema_oscuro(pagina):
    hoja = re.search(r'href="/api/estaticos/(portal/[^"]+\.css)"', pagina)
    assert hoja
    with open(finders.find(hoja[1]), encoding="utf-8") as f:
        assert "prefers-color-scheme: dark" in f.read()


def test_no_publica_correos(pagina):
    assert not re.search(r"[\w.+-]+@[\w-]+\.\w+", pagina)


def test_solo_admite_lectura(client):
    assert client.post("/").status_code == 405
