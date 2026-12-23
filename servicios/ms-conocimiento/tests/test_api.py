"""C-10: solo SA-02 con alcance, y la PYME siempre del token (nunca del cuerpo)."""
import pytest
from fastapi.testclient import TestClient

from ms_conocimiento.adaptadores.entrada.api import crear_app
from tests.claves import PARES, publicas, token

FRAGMENTO = {"fragmento_id": 5, "documento_id": 11, "pagina": 14, "texto": "Cambiar aceite cada 500 h",
             "fuente": "Manual Haas", "url": "https://ejemplo.mx/m.pdf", "fecha_verificacion": "2026-11-02",
             "hash_contenido": "h1", "aprobado": True}


def manual(**cambios):
    """Una fila de documento tal como la devuelve el repositorio real."""
    return {"id": 11, "pyme_id": 1, "marca": "Haas", "modelo": "VF-2", "fuente": "Manual Haas",
            "url": "https://ejemplo.mx/m.pdf", "hash_contenido": "h1", "aprobado": False, **cambios}


class RepoFalso:
    def __init__(self):
        self.visto = None

    def buscar(self, **kwargs):
        self.visto = kwargs
        return [FRAGMENTO]

    def registrar_manual(self, **kwargs):
        self.visto = kwargs
        return 11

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
    cliente.repo.listar = lambda *, pyme_id: [manual(pyme_id=pyme_id)]
    r = cliente.get("/v1/manuales", headers=cab())
    assert r.status_code == 200 and r.json()[0]["pyme_id"] == 1
    assert cliente.get("/v1/manuales", headers=cab(scope="conocimiento:editar")).status_code == 403


def test_detalle_devuelve_markdown_para_revisar(cliente):
    cliente.repo.obtener = lambda *, pyme_id, documento_id: manual(
        id=documento_id, pyme_id=pyme_id, markdown="# Manual p.14")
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


DIMENSION = 1024


@pytest.mark.parametrize("embedding", [
    [0.1] * (DIMENSION - 1),
    [0.1] * (DIMENSION + 1),
    "NaN",
    "Infinity",
])
def test_buscar_rechaza_un_embedding_que_no_es_de_1024_valores_finitos(cliente, embedding):
    """DT-94: antes se recortaba en silencio a 1024 y NaN llegaba a PostgreSQL como 500."""
    if isinstance(embedding, str):  # el cliente de pruebas no serializa NaN: se envía el JSON crudo, como un cliente hostil
        valores = ",".join(["0.1"] * (DIMENSION - 1) + [embedding])
    else:
        valores = ",".join(str(v) for v in embedding)
    cuerpo = '{"marca":"Haas","modelo":"VF-2","consulta":"aceite","embedding":[' + valores + ']}'
    r = cliente.post("/v1/buscar", content=cuerpo, headers=cab() | {"Content-Type": "application/json"})

    assert r.status_code == 422 and cliente.repo.visto is None
    assert r.headers["content-type"].startswith("application/problem+json")


def test_buscar_acepta_un_embedding_de_1024_valores(cliente):
    r = cliente.post("/v1/buscar", json={"marca": "Haas", "modelo": "VF-2", "consulta": "aceite",
                                         "embedding": [0.1] * DIMENSION}, headers=cab())
    assert r.status_code == 200


@pytest.mark.parametrize("cuerpo", [
    {"consulta": "x" * 2001},
    {"top_k": 0},
    {"top_k": 11},
    {"marca": "x" * 201},
])
def test_buscar_acota_la_consulta_y_top_k(cliente, cuerpo):
    base = {"marca": "Haas", "modelo": "VF-2", "consulta": "aceite"} | cuerpo
    r = cliente.post("/v1/buscar", json=base, headers=cab())
    assert r.status_code == 422 and cliente.repo.visto is None


def test_crear_manual_acota_el_markdown(cliente):
    nuevo = {"pyme_id": 1, "marca": "Haas", "modelo": "VF-2", "fuente": "Manual", "url": "https://ejemplo.mx/m.pdf",
             "hash_contenido": "h" * 64, "markdown": "x" * 2_000_001}
    r = cliente.post("/v1/manuales", json=nuevo, headers=cab("conocimiento:editar"))
    assert r.status_code == 422 and cliente.repo.visto is None


def test_el_hash_del_contenido_lo_calcula_el_servidor(cliente):
    """DT-94: el hash del cliente no es de fiar; deduplica y marca versiones."""
    import hashlib
    nuevo = {"pyme_id": 1, "marca": "Haas", "modelo": "VF-2", "fuente": "Manual", "url": "https://ejemplo.mx/m.pdf",
             "hash_contenido": "mentira", "markdown": "# Mantenimiento\nCambiar aceite"}
    r = cliente.post("/v1/manuales", json=nuevo, headers=cab("conocimiento:editar"))
    assert r.status_code == 201
    assert cliente.repo.visto["hash_contenido"] == hashlib.sha256(nuevo["markdown"].encode()).hexdigest()


def test_una_aprobacion_en_conflicto_responde_409(cliente):
    from ms_conocimiento.dominio.errores import ConflictoDeAprobacion

    def choca(**_):
        raise ConflictoDeAprobacion()
    cliente.repo.aprobar = choca
    r = cliente.post("/v1/manuales/11/aprobar", json={"pyme_id": 1}, headers=cab(scope="conocimiento:editar"))
    assert r.status_code == 409
