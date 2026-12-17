"""C-10: solo SA-02 con alcance, y la PYME siempre del token (nunca del cuerpo)."""
import pytest
from fastapi.testclient import TestClient

from ms_conocimiento.adaptadores.entrada.api import crear_app
from tests.claves import PARES, publicas, token

FRAGMENTO = {"fragmento_id": 5, "documento_id": 11, "pagina": 14, "texto": "Cambiar aceite cada 500 h",
             "fuente": "Manual Haas", "url": "https://ejemplo.mx/m.pdf", "fecha_verificacion": "2026-11-02",
             "hash_contenido": "h1", "aprobado": True}


class RepoFalso:
    def __init__(self):
        self.visto = None

    def buscar(self, **kwargs):
        self.visto = kwargs
        return [FRAGMENTO]

    def crear_documento(self, **kwargs):
        self.visto = kwargs
        return 11

    def indexar(self, **kwargs):
        self.visto = kwargs
        return 1

    def aprobar(self, **kwargs):
        self.visto = kwargs
        return True

    def rechazar(self, **kwargs):
        self.visto = kwargs
        return True


@pytest.fixture
def cliente():
    repo = RepoFalso()
    c = TestClient(crear_app(publicas("SA-02"), repo), raise_server_exceptions=False)
    c.repo = repo
    return c


def cab(scope="conocimiento:leer", cuenta="SA-02", pyme=1):
    return {"Authorization": "Bearer " + token(cuenta, scope=scope, pyme=pyme, clave=PARES[cuenta])}


def test_sa02_busca_y_la_pyme_sale_del_token(cliente):
    r = cliente.post("/v1/buscar", json={"marca": "Haas", "modelo": "VF-2", "consulta": "aceite"}, headers=cab())

    assert r.status_code == 200 and r.json() == [FRAGMENTO]
    assert cliente.repo.visto["pyme_id"] == 1 and "pyme_id" not in r.json()[0]


@pytest.mark.parametrize("cabeceras", [
    {"Authorization": "Bearer " + token("SA-01", scope="conocimiento:leer", pyme=1, clave=PARES["SA-01"])},
    {"Authorization": "Bearer " + token("SA-02", scope="diagnosticos:crear", pyme=1)},
])
def test_otra_cuenta_o_alcance_se_rechaza(cliente, cabeceras):
    r = cliente.post("/v1/buscar", json={"marca": "Haas", "modelo": "VF-2", "consulta": "aceite"}, headers=cabeceras)
    assert r.status_code in (401, 403) and cliente.repo.visto is None


def test_un_token_de_otra_pyme_solo_ve_su_pyme(cliente):
    r = cliente.post("/v1/buscar", json={"marca": "Haas", "modelo": "VF-2", "consulta": "aceite"}, headers=cab(pyme=2))
    assert r.status_code == 200 and cliente.repo.visto["pyme_id"] == 2


def test_listar_exige_leer_y_devuelve_los_de_la_pyme_del_token(cliente):
    cliente.repo.listar = lambda *, pyme_id: [{"id": 11, "pyme_id": pyme_id, "aprobado": False}]
    r = cliente.get("/v1/manuales", headers=cab())
    assert r.status_code == 200 and r.json()[0]["pyme_id"] == 1
    assert cliente.get("/v1/manuales", headers=cab(scope="conocimiento:editar")).status_code == 403


def test_detalle_devuelve_markdown_para_revisar(cliente):
    cliente.repo.obtener = lambda *, pyme_id, documento_id: {"id": documento_id, "pyme_id": pyme_id,
                                                             "markdown": "# Manual p.14"}
    r = cliente.get("/v1/manuales/11", headers=cab())
    assert r.status_code == 200 and r.json()["markdown"] == "# Manual p.14"
    assert cliente.get("/v1/manuales/11", headers=cab(scope="conocimiento:editar")).status_code == 403


def test_aprobar_exige_editar_y_usa_la_pyme_del_token(cliente):
    cuerpo = {"pyme_id": 1}
    assert cliente.post("/v1/manuales/11/aprobar", json=cuerpo, headers=cab()).status_code == 403

    r = cliente.post("/v1/manuales/11/aprobar", json=cuerpo, headers=cab(scope="conocimiento:editar"))

    assert r.status_code == 200 and cliente.repo.visto == {"pyme_id": 1, "documento_id": 11}


def test_crear_rechaza_una_pyme_distinta_a_la_del_token(cliente):
    cuerpo = {"pyme_id": 2, "marca": "Haas", "modelo": "VF-2", "fuente": "Manual", "url": "https://x",
              "hash_contenido": "h1", "markdown": "# Manual"}
    assert cliente.post("/v1/manuales", json=cuerpo, headers=cab(scope="conocimiento:editar")).status_code == 403


def test_toda_respuesta_lleva_la_correlacion(cliente):
    assert cliente.get("/v1/salud").headers["x-request-id"]
    r = cliente.get("/v1/salud", headers={"X-Request-ID": "abc123"})
    assert r.headers["x-request-id"] == "abc123"


def test_el_contrato_no_declara_autenticacion_ni_cuerpo_en_salud(cliente):
    """H-13: /salud es pública y sin cuerpo; declararle 401/403/422 enseña errores que no existen."""
    respuestas = cliente.app.openapi()["paths"]["/v1/salud"]["get"]["responses"]
    assert set(respuestas) == {"200"}


def test_los_errores_son_problem_json_y_el_401_conserva_su_cabecera(cliente):
    """H-64: el contrato promete problem+json; el runtime debe cumplirlo también sin token y en 422/404."""
    validacion = cliente.post("/v1/buscar", json={"modelo": "VF-2", "consulta": "aceite"}, headers=cab())
    assert validacion.status_code == 422
    assert validacion.headers["content-type"].startswith("application/problem+json")
    assert "input" not in validacion.json()

    ruta = cliente.get("/v1/no-existe")
    assert ruta.status_code == 404
    assert ruta.headers["content-type"].startswith("application/problem+json")

    sin_token = cliente.get("/v1/manuales")
    assert sin_token.status_code == 401
    assert sin_token.headers["content-type"].startswith("application/problem+json")
    assert sin_token.headers["www-authenticate"] == "Bearer"
