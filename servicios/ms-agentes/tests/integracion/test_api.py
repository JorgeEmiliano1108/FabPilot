import time

import jwt
import pytest
from fastapi.testclient import TestClient

from ms_agentes.arranque.principal import montar
from ms_agentes.dominio.modelos import Diagnostico, EstadoDiagnostico, ResultadoDeEjecucion

CLAVES = {"SA-01": "k1" * 20}
URL = "/v1/diagnosticos"
CUERPO = {"pyme_id": 1, "maquina_id": 7, "alerta_id": 42}


def cab(cuenta="SA-01", scope="diagnosticos:iniciar", pyme=1, clave=None):
    return {"Authorization": "Bearer " + jwt.encode({"sub": cuenta, "scope": scope, "pyme": pyme, "exp": int(time.time()) + 300}, clave or "k1" * 20, algorithm="HS256")}


@pytest.fixture
def cliente():
    visto = []

    def ejecutar(ctx):
        visto.append(ctx)
        return ResultadoDeEjecucion(diagnostico=Diagnostico(estado=EstadoDiagnostico.SIN_EVIDENCIA_SUFICIENTE), pasos=4, traza_id="t")
    c = TestClient(montar(ejecutar, CLAVES), raise_server_exceptions=False)
    c.visto = visto
    return c


def test_django_inicia_un_diagnostico_para_su_pyme(cliente):
    r = cliente.post(URL, json=CUERPO, headers=cab())
    assert r.status_code == 200 and r.json()["diagnostico"]["estado"] == "sin_evidencia_suficiente" and len(cliente.visto) == 1


def test_sin_token_o_con_clave_ajena_es_401(cliente):
    assert cliente.post(URL, json=CUERPO).status_code == 401
    assert cliente.post(URL, json=CUERPO, headers=cab(clave="x" * 30)).status_code == 401


@pytest.mark.parametrize("cabeceras", [cab(scope="otra:cosa"), cab(pyme=2)])
def test_alcance_o_pyme_distintos_son_403_y_no_ejecutan(cliente, cabeceras):
    assert cliente.post(URL, json=CUERPO, headers=cabeceras).status_code == 403 and cliente.visto == []


def test_el_cuerpo_no_admite_campos_extra(cliente):
    assert cliente.post(URL, json={**CUERPO, "aprobar": True}, headers=cab()).status_code == 422


def test_sin_documentacion_publica(cliente):
    assert [cliente.get(u).status_code for u in ("/docs", "/openapi.json")] == [404, 404]
