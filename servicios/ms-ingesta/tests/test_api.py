"""Contrato HTTP de C-11 con SA-06 real de prueba."""
import time

import jwt
from fastapi.testclient import TestClient

from ms_ingesta.adaptadores.entrada.api import crear_app
from tests.claves import PARES
from tests.pdf import pdf_con_texto

URL = "https://manuales.ejemplo.mx/haas/vf2"
HTML = """<html><head><title>Manual VF-2</title></head><body>
<h1>Mantenimiento p.14</h1><p>Cambiar aceite cada 500 horas de operación.</p>
</body></html>"""


class DescargadorFalso:
    def __init__(self, datos=None, tipo="text/html"):
        self.datos = (HTML.encode() if datos is None else datos)
        self.tipo = tipo

    def descargar(self, url):
        return self.datos, self.tipo


class DescargadorQueFalla:
    def descargar(self, url):
        from ms_ingesta.dominio.errores import FuenteNoPermitida
        raise FuenteNoPermitida("host_no_permitido")


def cabecera(**claims):
    ahora = int(time.time())
    datos = {"sub": "SA-06", "scope": "ingesta:extraer", "pyme": 0, "iat": ahora, "exp": ahora + 300,
             "aud": "ms-ingesta", "iss": "fabpilot", "jti": "prueba"}
    datos.update(claims)
    return {"Authorization": "Bearer " + jwt.encode(datos, PARES["SA-06"], algorithm="EdDSA", headers={"kid": "SA-06"})}


def cliente(descargador=None):
    return TestClient(crear_app(
        claves={"SA-06": PARES["SA-06"].public_key()},
        descargador=descargador or DescargadorFalso(),
    ))


def test_salud_no_requiere_token():
    assert cliente().get("/v1/salud").json() == {"estado": "ok"}


def test_extrae_markdown_con_procedencia_y_paginas():
    r = cliente().post("/v1/extraer", json={"url": URL, "marca": "Haas", "modelo": "VF-2"}, headers=cabecera())
    assert r.status_code == 200, r.text
    datos = r.json()
    assert datos["fuente"] == "Manual VF-2" and datos["url"] == URL
    assert datos["hash_contenido"] and datos["paginas"] == 1
    assert "Cambiar aceite cada 500 horas" in datos["markdown"]


def test_extrae_pdf_con_dos_paginas():
    pdf = pdf_con_texto(["Cambiar aceite cada 500 horas.", "Revisar el filtro cada 6 meses."])
    r = cliente(DescargadorFalso(pdf, "application/pdf")).post(
        "/v1/extraer", json={"url": f"{URL}.pdf", "marca": "Haas", "modelo": "VF-2"}, headers=cabecera())
    assert r.status_code == 200, r.text
    datos = r.json()
    assert datos["paginas"] == 2 and datos["metadatos"]["tipo"] == "pdf"
    assert "<!-- pagina: 2 -->" in datos["markdown"] and "Revisar el filtro" in datos["markdown"]


def test_rechaza_otra_cuenta_y_otro_alcance():
    c = cliente()
    otro = jwt.encode({"sub": "SA-02", "scope": "ingesta:extraer", "pyme": 0, "exp": int(time.time()) + 300},
                      PARES["SA-02"], algorithm="EdDSA", headers={"kid": "SA-02"})
    assert c.post("/v1/extraer", json={"url": URL, "marca": "H", "modelo": "M"},
                  headers={"Authorization": f"Bearer {otro}"}).status_code == 401
    assert c.post("/v1/extraer", json={"url": URL, "marca": "H", "modelo": "M"},
                  headers=cabecera(scope="conocimiento:leer")).status_code == 403


def test_un_host_denegado_devuelve_400_sin_contenido():
    r = cliente(DescargadorQueFalla()).post(
        "/v1/extraer", json={"url": URL, "marca": "H", "modelo": "M"}, headers=cabecera())
    assert r.status_code == 400 and r.json()["detalle"] == "host_no_permitido"
