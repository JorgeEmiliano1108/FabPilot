"""F2.2 · Búsqueda de conocimiento para el Asistente de IA (ADR 0044): PYME del token y solo SA-02."""
from rest_framework.test import APIClient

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


def test_sa02_busca_conocimiento_y_la_pyme_sale_del_token(monkeypatch):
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


def test_sin_alcance_o_otra_cuenta_no_puede_buscar(monkeypatch):
    from aplicaciones.conocimiento import repositorio
    monkeypatch.setattr(repositorio, "buscar", lambda **_: [FRAGMENTO])
    cuerpo = {"marca": "Haas", "modelo": "VF-2", "consulta": "aceite"}

    assert cliente(1, cuenta="SA-01").post(URL, cuerpo, format="json").status_code in (401, 403)
    assert cliente(1, alcance="diagnosticos:crear").post(URL, cuerpo, format="json").status_code == 403
