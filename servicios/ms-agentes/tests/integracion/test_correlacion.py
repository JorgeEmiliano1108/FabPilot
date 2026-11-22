"""S3 / DT-07: la correlación llega al servicio: cabecera, contexto y línea de acceso."""
import logging

import pytest
from fastapi.testclient import TestClient

from ms_agentes.arranque.principal import montar
from ms_agentes.dominio.modelos import Diagnostico, EstadoDiagnostico, ResultadoDeEjecucion
from tests.claves import publicas
from tests.integracion.test_api import cab

URL = "/v1/diagnosticos"
CUERPO = {"pyme_id": 1, "maquina_id": 7, "alerta_id": 42}


@pytest.fixture
def cliente():
    def ejecutar(ctx):
        return ResultadoDeEjecucion(diagnostico=Diagnostico(estado=EstadoDiagnostico.SIN_EVIDENCIA_SUFICIENTE), pasos=4, traza_id="t")
    return TestClient(montar(ejecutar, publicas("SA-01")), raise_server_exceptions=False)


@pytest.fixture(autouse=True)
def capturar(caplog):
    caplog.set_level(logging.INFO)


def acceso(caplog):
    return [r for r in caplog.records if r.name == "acceso"]


def test_la_cabecera_valida_se_ecoa_y_la_linea_lleva_el_id(cliente, caplog):
    r = cliente.post(URL, json=CUERPO, headers={**cab(), "X-Request-ID": "cliente-123"})
    assert r.status_code == 200 and r.headers["x-request-id"] == "cliente-123"
    [linea] = acceso(caplog)
    assert linea.request_id == "cliente-123" and linea.campos["estado"] == 200 and linea.campos["ruta"] == URL


@pytest.mark.parametrize("valor", ['"><script>', "corto", "x" * 65, "a b"])
def test_la_cabecera_invalida_se_sustituye(valor, cliente, caplog):
    r = cliente.post(URL, json=CUERPO, headers={**cab(), "X-Request-ID": valor})
    identificador = r.headers["x-request-id"]
    assert len(identificador) == 32 and valor not in caplog.text


def test_sin_cabecera_se_genera_una(cliente, caplog):
    r = cliente.post(URL, json=CUERPO, headers=cab())
    assert len(r.headers["x-request-id"]) == 32 and acceso(caplog)[0].request_id == r.headers["x-request-id"]


def test_dos_peticiones_no_comparten_id(cliente):
    assert cliente.post(URL, json=CUERPO, headers=cab()).headers["x-request-id"] != cliente.post(URL, json=CUERPO, headers=cab()).headers["x-request-id"]


def test_un_401_deja_acceso_y_seguridad_con_el_mismo_id(cliente, caplog):
    r = cliente.post(URL, json=CUERPO, headers={"X-Request-ID": "peticion401"})
    assert r.status_code == 401 and r.headers["x-request-id"] == "peticion401"
    [linea] = acceso(caplog)
    [evento] = [x for x in caplog.records if x.name == "seguridad"]
    assert linea.request_id == evento.request_id == "peticion401"
    assert linea.campos["estado"] == 401 and evento.campos["evento"] == "solicitud_denegada"


def test_un_404_lleva_cabecera_y_no_es_evento_de_seguridad(cliente, caplog):
    r = cliente.post("/v1/no-existe", json=CUERPO)
    assert r.status_code == 404 and "x-request-id" in r.headers
    assert len(acceso(caplog)) == 1 and [x for x in caplog.records if x.name == "seguridad"] == []


def test_la_query_no_llega_al_log(cliente, caplog):
    cliente.post("/v1/no-existe?email=persona@ejemplo.com", json=CUERPO)
    [linea] = acceso(caplog)
    assert linea.campos["ruta"] == "/v1/no-existe" and "persona@ejemplo.com" not in str(linea.campos)
