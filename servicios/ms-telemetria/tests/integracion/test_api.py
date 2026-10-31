"""P-I01 (parte HTTP): lectura válida guardada, inválida 422 con registro; P-S04: token ajeno 403."""
import time
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient

from ms_telemetria.arranque.principal import montar
from ms_telemetria.dominio.casos_de_uso import ConsultarLecturas, RecibirLectura, RegistrarRechazoDeEsquema
from tests.unidad.test_casos_de_uso import Dispositivos, Lecturas, Rechazos

CLAVES = {"SA-01": "k1" * 20, "SA-02": "k2" * 20, "SA-03": "k3" * 20}
AHORA = datetime.now(timezone.utc)


@pytest.fixture
def entorno():
    d, l, r = Dispositivos(), Lecturas(), Rechazos()
    app = montar(RecibirLectura(d, l, r), ConsultarLecturas(l), RegistrarRechazoDeEsquema(d, r), CLAVES)
    return TestClient(app), l, r


def cuerpo(**extra):
    return {"dispositivo_id": "sim-01", "marca_de_tiempo": AHORA.isoformat(), "valores": {"vibracion_mm_s": 7.8}, **extra}


def con(token):
    return {"Authorization": f"Bearer {token}"}


def servicio(cuenta, scope="lecturas:leer", pyme=1, clave=None):
    return jwt.encode({"sub": cuenta, "scope": scope, "pyme": pyme, "exp": int(time.time()) + 300}, clave or CLAVES[cuenta], algorithm="HS256")


def test_lectura_valida_se_guarda(entorno):
    cliente, lecturas, _ = entorno
    r = cliente.post("/v1/ingesta/lecturas", json=cuerpo(), headers=con("token-sim-01"))
    assert r.status_code == 201 and r.json() == {"id": "L-1"} and len(lecturas.guardadas) == 1


def test_fuera_de_esquema_es_422_con_registro_y_sin_eco(entorno):
    cliente, lecturas, rechazos = entorno
    r = cliente.post("/v1/ingesta/lecturas", json=cuerpo(valores={}), headers=con("token-sim-01"))
    assert r.status_code == 422 and lecturas.guardadas == []
    assert r.json()["campos"] == ["valores"] and "7.8" not in r.text
    assert rechazos.registro == [("sim-01", "fuera de esquema: valores")]


def test_token_de_otro_dispositivo_es_403(entorno):
    cliente, lecturas, _ = entorno
    r = cliente.post("/v1/ingesta/lecturas", json=cuerpo(), headers=con("token-sim-02"))
    assert r.status_code == 403 and lecturas.guardadas == []


def test_sin_token_o_token_desconocido_es_401(entorno):
    cliente, _, _ = entorno
    assert cliente.post("/v1/ingesta/lecturas", json=cuerpo()).status_code == 401
    assert cliente.post("/v1/ingesta/lecturas", json=cuerpo(), headers=con("inventado")).status_code == 401


def test_no_publica_documentacion_interactiva(entorno):
    cliente, _, _ = entorno
    assert [cliente.get(u).status_code for u in ("/docs", "/redoc", "/openapi.json")] == [404, 404, 404]


PARAMS = lambda **k: {"pyme_id": 1, "maquina_id": 7, "desde": (AHORA - timedelta(days=1)).isoformat(), "hasta": AHORA.isoformat(), **k}


@pytest.mark.parametrize("cuenta", ["SA-01", "SA-02", "SA-03"])
def test_cuentas_autorizadas_leen_con_su_alcance(entorno, cuenta):
    assert entorno[0].get("/v1/lecturas", params=PARAMS(), headers=con(servicio(cuenta))).status_code == 200


def test_sin_token_de_servicio_es_401_y_con_clave_ajena_tambien(entorno):
    cliente = entorno[0]
    assert cliente.get("/v1/lecturas", params=PARAMS()).status_code == 401
    assert cliente.get("/v1/lecturas", params=PARAMS(), headers=con(servicio("SA-02", clave="otra" * 10))).status_code == 401


def test_alcance_o_pyme_equivocados_son_403(entorno):
    cliente = entorno[0]
    assert cliente.get("/v1/lecturas", params=PARAMS(), headers=con(servicio("SA-02", scope="otra:cosa"))).status_code == 403
    assert cliente.get("/v1/lecturas", params=PARAMS(pyme_id=2), headers=con(servicio("SA-02", pyme=1))).status_code == 403  # PYME ajena


def test_un_dispositivo_no_puede_leer(entorno):
    assert entorno[0].get("/v1/lecturas", params=PARAMS(), headers=con("token-sim-01")).status_code == 401  # SA-05 no lee nada


def test_los_errores_usan_el_mismo_formato_que_el_resto_de_la_api(entorno):
    cliente, _, _ = entorno
    for r in (cliente.post("/v1/ingesta/lecturas", json=cuerpo(), headers=con("token-sim-02")),   # 403
              cliente.post("/v1/ingesta/lecturas", json=cuerpo()),                                  # 401
              cliente.get("/ruta-que-no-existe")):                                                  # 404
        assert set(r.json()) == {"detalle"}, r.json()


def test_un_error_inesperado_no_filtra_detalles():
    class Roto:
        def __call__(self, *a, **k):
            raise RuntimeError("secreto-interno: contraseña de la base")
    d, l, r = Dispositivos(), Lecturas(), Rechazos()
    cliente = TestClient(montar(Roto(), ConsultarLecturas(l), RegistrarRechazoDeEsquema(d, r), CLAVES), raise_server_exceptions=False)
    resp = cliente.post("/v1/ingesta/lecturas", json=cuerpo(), headers=con("token-sim-01"))
    assert resp.status_code == 500 and resp.json() == {"detalle": "Ocurrió un error. Inténtalo de nuevo."}
    assert "secreto-interno" not in resp.text
