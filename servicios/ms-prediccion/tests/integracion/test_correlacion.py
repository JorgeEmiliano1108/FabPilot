"""S3 / DT-07: la correlación llega al servicio: cabecera, contexto y línea de acceso."""
import logging

from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from ms_prediccion.adaptadores.salida.modelo_y_almacen import AlmacenEnMemoria
from ms_prediccion.arranque.principal import montar
from ms_prediccion.dominio.casos_de_uso import ConsultarRiesgo
from ms_prediccion.dominio.modelos import PuntajeDeRiesgo
from tests.claves import publicas


@pytest.fixture
def cliente():
    almacen = AlmacenEnMemoria()
    almacen.guardar(PuntajeDeRiesgo(pyme_id=1, maquina_id=7, valor=0.82, umbral=0.7, calculado_en=datetime.now(timezone.utc)))
    return TestClient(montar(ConsultarRiesgo(almacen), publicas("SA-02")), raise_server_exceptions=False)


@pytest.fixture(autouse=True)
def capturar(caplog):
    caplog.set_level(logging.INFO)


def acceso(caplog):
    return [r for r in caplog.records if r.name == "acceso"]


def test_la_cabecera_valida_se_ecoa_y_la_linea_lleva_el_id(cliente, caplog):
    r = cliente.get("/v1/salud", headers={"X-Request-ID": "cliente-123"})
    assert r.status_code == 200 and r.headers["x-request-id"] == "cliente-123"
    [linea] = acceso(caplog)
    assert linea.request_id == "cliente-123" and linea.campos["estado"] == 200 and linea.campos["ruta"] == "/v1/salud"


@pytest.mark.parametrize("valor", ['"><script>', "corto", "x" * 65, "a b"])
def test_la_cabecera_invalida_se_sustituye(valor, cliente, caplog):
    r = cliente.get("/v1/salud", headers={"X-Request-ID": valor})
    identificador = r.headers["x-request-id"]
    assert len(identificador) == 32 and valor not in caplog.text


def test_sin_cabecera_se_genera_una(cliente, caplog):
    r = cliente.get("/v1/salud")
    assert len(r.headers["x-request-id"]) == 32 and acceso(caplog)[0].request_id == r.headers["x-request-id"]


def test_dos_peticiones_no_comparten_id(cliente):
    assert cliente.get("/v1/salud").headers["x-request-id"] != cliente.get("/v1/salud").headers["x-request-id"]


def test_un_401_deja_acceso_y_seguridad_con_el_mismo_id(cliente, caplog):
    r = cliente.get("/v1/riesgo", params={"pyme_id": 1, "maquina_id": 7}, headers={"X-Request-ID": "peticion401"})
    assert r.status_code == 401 and r.headers["x-request-id"] == "peticion401"
    [linea] = acceso(caplog)
    [evento] = [x for x in caplog.records if x.name == "seguridad"]
    assert linea.request_id == evento.request_id == "peticion401"
    assert linea.campos["estado"] == 401 and evento.campos["evento"] == "solicitud_denegada"


def test_un_404_lleva_cabecera_y_no_es_evento_de_seguridad(cliente, caplog):
    r = cliente.get("/v1/no-existe")
    assert r.status_code == 404 and "x-request-id" in r.headers
    assert len(acceso(caplog)) == 1 and [x for x in caplog.records if x.name == "seguridad"] == []


def test_la_query_no_llega_al_log(cliente, caplog):
    cliente.get("/v1/no-existe?email=persona@ejemplo.com")
    [linea] = acceso(caplog)
    assert linea.campos["ruta"] == "/v1/no-existe" and "persona@ejemplo.com" not in str(linea.campos)
