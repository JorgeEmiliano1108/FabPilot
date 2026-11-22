"""S3 / DT-07: la correlación llega al servicio: cabecera, contexto y línea de acceso."""
import logging

import pytest
from fastapi.testclient import TestClient

from ms_telemetria.arranque.principal import montar
from ms_telemetria.dominio.casos_de_uso import ConsultarLecturas, RecibirLectura, RegistrarRechazoDeEsquema
from tests.claves import publicas
from tests.unidad.test_casos_de_uso import Dispositivos, Lecturas, Rechazos


@pytest.fixture
def entorno():
    d, l, r = Dispositivos(), Lecturas(), Rechazos()
    app = montar(RecibirLectura(d, l, r), ConsultarLecturas(l), RegistrarRechazoDeEsquema(d, r), publicas("SA-01", "SA-02", "SA-03"))
    return TestClient(app), l, r


@pytest.fixture(autouse=True)
def capturar(caplog):
    caplog.set_level(logging.INFO)


def acceso(caplog):
    return [r for r in caplog.records if r.name == "acceso"]


def test_la_cabecera_valida_se_ecoa_y_la_linea_lleva_el_id(entorno, caplog):
    cliente, _, _ = entorno
    r = cliente.get("/v1/salud", headers={"X-Request-ID": "cliente-123"})
    assert r.status_code == 200 and r.headers["x-request-id"] == "cliente-123"
    [linea] = acceso(caplog)
    assert linea.request_id == "cliente-123" and linea.campos["estado"] == 200 and linea.campos["ruta"] == "/v1/salud"


@pytest.mark.parametrize("valor", ['"><script>', "corto", "x" * 65, "a b"])
def test_la_cabecera_invalida_se_sustituye(valor, entorno, caplog):
    cliente, _, _ = entorno
    r = cliente.get("/v1/salud", headers={"X-Request-ID": valor})
    identificador = r.headers["x-request-id"]
    assert len(identificador) == 32 and valor not in caplog.text


def test_sin_cabecera_se_genera_una(entorno, caplog):
    cliente, _, _ = entorno
    r = cliente.get("/v1/salud")
    assert len(r.headers["x-request-id"]) == 32 and acceso(caplog)[0].request_id == r.headers["x-request-id"]


def test_dos_peticiones_no_comparten_id(entorno):
    cliente, _, _ = entorno
    assert cliente.get("/v1/salud").headers["x-request-id"] != cliente.get("/v1/salud").headers["x-request-id"]


def test_un_401_deja_acceso_y_seguridad_con_el_mismo_id(entorno, caplog):
    cliente, _, _ = entorno
    r = cliente.post("/v1/ingesta/lecturas", json={}, headers={"X-Request-ID": "peticion401"})
    assert r.status_code == 401 and r.headers["x-request-id"] == "peticion401"
    [linea] = acceso(caplog)
    [evento] = [x for x in caplog.records if x.name == "seguridad"]
    assert linea.request_id == evento.request_id == "peticion401"
    assert linea.campos["estado"] == 401 and evento.campos["evento"] == "solicitud_denegada"


def test_un_404_lleva_cabecera_y_no_es_evento_de_seguridad(entorno, caplog):
    cliente, _, _ = entorno
    r = cliente.get("/v1/no-existe")
    assert r.status_code == 404 and "x-request-id" in r.headers
    assert len(acceso(caplog)) == 1 and [x for x in caplog.records if x.name == "seguridad"] == []


def test_la_query_no_llega_al_log(entorno, caplog):
    cliente, _, _ = entorno
    cliente.get("/v1/no-existe?email=persona@ejemplo.com")
    [linea] = acceso(caplog)
    assert linea.campos["ruta"] == "/v1/no-existe" and "persona@ejemplo.com" not in str(linea.campos)
