"""F2.2 · Búsqueda de conocimiento para el Asistente de IA (ADR 0044): PYME del token y solo SA-02."""
import jwt
import pytest
from nucleo_comun import cliente_interno
from cryptography.hazmat.primitives import serialization
from rest_framework.test import APIClient

from aplicaciones.conocimiento import repositorio
from tests.claves import PARES
from tests.claves import token as firmar

URL = "/api/interno/v1/conocimiento/buscar/"


def cliente(pyme_id, cuenta="SA-02", alcance="conocimiento:leer"):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {firmar(cuenta, scope=alcance, pyme=pyme_id)}")
    return c


FRAGMENTO = {
    "fragmento_id": 5, "documento_id": 11, "pagina": 14, "texto": "Cambiar aceite cada 500 h",
    "fuente": "Manual Haas", "url": "https://ejemplo.mx/manual.pdf", "fecha_verificacion": "2026-11-02",
    "hash_contenido": "abc", "aprobado": True,
}


def test_sa02_busca_conocimiento_y_la_pyme_sale_del_token(db, monkeypatch):  # db: la autenticación consume el jti (DT-97)
    vistos = []

    def buscar(**kwargs):
        vistos.append(kwargs)
        return [FRAGMENTO]

    from aplicaciones.conocimiento import repositorio
    monkeypatch.setattr(repositorio, "buscar", buscar)

    r = cliente(1).post(URL, {"marca": "Haas", "modelo": "VF-2", "consulta": "aceite"}, format="json")

    assert r.status_code == 200, r.content
    assert r.json() == [FRAGMENTO]
    assert vistos == [{"pyme_id": 1, "marca": "Haas", "modelo": "VF-2", "consulta": "aceite",
                       "embedding": None, "top_k": 5}]


def test_un_embedding_gigante_es_400(db, monkeypatch):
    """DT-103: la lista de entrada tiene tope declarado; antes se aceptaba cualquiera."""
    from aplicaciones.conocimiento import repositorio
    monkeypatch.setattr(repositorio, "buscar", lambda **_: [])
    r = cliente(1).post(URL, {"marca": "Haas", "modelo": "VF-2", "consulta": "aceite",
                             "embedding": [0.0] * 1025}, format="json")
    assert r.status_code == 422
    assert r["Content-Type"].startswith("application/problem+json")


def test_c03_emite_sa02_solo_con_el_alcance_y_la_pyme_del_token(monkeypatch):
    pem = PARES["SA-02"].private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode()
    monkeypatch.setenv("JWT_SA_02_PRIVADA", pem)

    visto = {}

    def urlopen(peticion, timeout, context):
        visto["token"] = peticion.headers["Authorization"].split()[1]
        raise OSError("sin red")

    monkeypatch.setattr(cliente_interno.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(cliente_interno, "contexto_tls_interno", lambda: None)
    monkeypatch.setattr(repositorio, "_URL", "https://ms-conocimiento:8000")
    with pytest.raises(repositorio.ConocimientoNoDisponible):
        repositorio._llamar("/v1/manuales", 7, "conocimiento:editar")
    token = visto["token"]
    cabecera = jwt.get_unverified_header(token)
    datos = jwt.decode(token, PARES["SA-02"].public_key(), algorithms=["EdDSA"], audience="ms-conocimiento")

    assert cabecera["alg"] == "EdDSA" and cabecera["kid"] == "SA-02"
    assert (datos["sub"], datos["pyme"], datos["scope"].split()) == ("SA-02", 7, ["conocimiento:editar"])


def test_sin_alcance_o_otra_cuenta_no_puede_buscar(db, monkeypatch):
    from aplicaciones.conocimiento import repositorio
    monkeypatch.setattr(repositorio, "buscar", lambda **_: [FRAGMENTO])
    cuerpo = {"marca": "Haas", "modelo": "VF-2", "consulta": "aceite"}

    assert cliente(1, cuenta="SA-01").post(URL, cuerpo, format="json").status_code in (401, 403)
    assert cliente(1, alcance="diagnosticos:crear").post(URL, cuerpo, format="json").status_code == 403
