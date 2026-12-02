"""F2.2 · T-07 contra C-03: SA-02 con `conocimiento:leer`, PYME del token y Fragmentos tipados."""
import json

import httpx
import jwt

from ms_agentes.adaptadores.salida.clientes_http import ClienteNucleo
from tests.claves import PARES


def cliente(transport):
    return ClienteNucleo("http://c03", PARES["SA-02"], httpx.Client(
        base_url="http://c03", transport=transport, follow_redirects=False))


FRAGMENTO = {
    "fragmento_id": 5, "documento_id": 11, "pagina": 14, "texto": "Cambiar aceite cada 500 h",
    "fuente": "Manual Haas", "url": "https://ejemplo.mx/manual.pdf", "fecha_verificacion": "2026-11-02",
    "hash_contenido": "abc", "aprobado": True,
}


def test_busca_fragmentos_con_sa02_y_sin_pyme_en_el_cuerpo():
    vistos = []

    def manejador(req):
        token = jwt.decode(req.headers["authorization"].split()[1], PARES["SA-02"].public_key(), algorithms=["EdDSA"])
        assert (token["sub"], token["pyme"], token["scope"].split()) == ("SA-02", 1, ["conocimiento:leer"])
        assert req.url.path == "/api/interno/v1/conocimiento/buscar/"
        vistos.append(json.loads(req.content))
        return httpx.Response(200, json=[FRAGMENTO])

    fragmentos = cliente(httpx.MockTransport(manejador)).buscar_conocimiento(
        pyme_id=1, marca="Haas", modelo="VF-2", consulta="aceite")

    assert len(fragmentos) == 1
    assert fragmentos[0].documento_id == 11 and fragmentos[0].pagina == 14
    assert fragmentos[0].fuente == "Manual Haas" and fragmentos[0].hash_contenido == "abc"
    assert vistos == [{"marca": "Haas", "modelo": "VF-2", "consulta": "aceite"}]


def test_un_rechazo_de_c03_no_pasa_desapercibido():
    transport = httpx.MockTransport(lambda _: httpx.Response(403))
    with __import__("pytest").raises(httpx.HTTPStatusError):
        cliente(transport).buscar_conocimiento(pyme_id=1, marca="Haas", modelo="VF-2", consulta="aceite")
