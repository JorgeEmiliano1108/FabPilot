import time
from datetime import datetime, timezone

import jwt
import pytest
from fastapi.testclient import TestClient

from ms_prediccion.arranque.principal import montar
from ms_prediccion.dominio.casos_de_uso import ConsultarRiesgo
from ms_prediccion.dominio.modelos import PuntajeDeRiesgo
from ms_prediccion.adaptadores.salida.modelo_y_almacen import AlmacenEnMemoria

CLAVES = {"SA-02": "k2" * 20}


def servicio(cuenta="SA-02", scope="riesgo:leer", pyme=1, clave=None):
    return {"Authorization": "Bearer " + jwt.encode({"sub": cuenta, "scope": scope, "pyme": pyme, "exp": int(time.time()) + 300}, clave or "k2" * 20, algorithm="HS256")}


@pytest.fixture
def cliente():
    almacen = AlmacenEnMemoria()
    almacen.guardar(PuntajeDeRiesgo(pyme_id=1, maquina_id=7, valor=0.82, umbral=0.7, calculado_en=datetime.now(timezone.utc)))
    return TestClient(montar(ConsultarRiesgo(almacen), CLAVES), raise_server_exceptions=False)


P = {"pyme_id": 1, "maquina_id": 7}


def test_salud_sin_credenciales(cliente):
    assert cliente.get("/v1/salud").json() == {"estado": "ok"}


def test_sa02_consulta_el_riesgo_de_su_pyme(cliente):
    r = cliente.get("/v1/riesgo", params=P, headers=servicio())
    assert r.status_code == 200 and r.json()["valor"] == 0.82


def test_sin_token_o_con_clave_ajena_es_401(cliente):
    assert cliente.get("/v1/riesgo", params=P).status_code == 401
    assert cliente.get("/v1/riesgo", params=P, headers=servicio(clave="x" * 30)).status_code == 401


@pytest.mark.parametrize("cabeceras,params", [
    (servicio(scope="otra:cosa"), P),            # alcance equivocado
    (servicio(pyme=2), P),                       # PYME ajena
])
def test_alcance_o_pyme_equivocados_son_403(cliente, cabeceras, params):
    assert cliente.get("/v1/riesgo", params=params, headers=cabeceras).status_code == 403


def test_maquina_sin_puntaje_es_404_con_formato_comun(cliente):
    r = cliente.get("/v1/riesgo", params={**P, "maquina_id": 99}, headers=servicio())
    assert r.status_code == 404 and set(r.json()) == {"detalle"}


def test_no_publica_documentacion(cliente):
    assert [cliente.get(u).status_code for u in ("/docs", "/openapi.json")] == [404, 404]
