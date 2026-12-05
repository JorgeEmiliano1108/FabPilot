"""Contrato HTTP de C-11 con SA-06 real de prueba."""
import time

import jwt
from fastapi.testclient import TestClient

from ms_ingesta.adaptadores.entrada.api import crear_app
from tests.claves import PARES

URL = "https://manuales.ejemplo.mx/haas/vf2"
HTML = """<html><head><title>Manual VF-2</title></head><body>
<h1>Mantenimiento p.14</h1><p>Cambiar aceite cada 500 horas de operación.</p>
</body></html>"""


class DescargadorFalso:
    def __init__(self, texto=HTML, tipo="text/html"):
        self.texto, self.tipo = texto, tipo

    def descargar(self, url):
        return self.texto, self.tipo


class DescargadorQueFalla:
    def descargar(self, url):
        from ms_ingesta.dominio.errores import FuenteNoPermitida
        raise FuenteNoPermitida("host_no_permitido")


def cabecera(**claims):
    datos = {"sub": "SA-06", "scope": "ingesta:extraer", "pyme": 0, "exp": int(time.time()) + 300}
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
