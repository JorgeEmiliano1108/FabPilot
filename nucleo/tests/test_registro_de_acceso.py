"""DT-82: la línea de acceso de gunicorn es JSON, con el sobre común y el ID de la solicitud que puso el middleware."""
import json
import logging
from datetime import timedelta
from types import SimpleNamespace

from gunicorn.config import Config

from nucleo_comun.acceso import RegistroDeAcceso

ID = "cd" * 16


def registrador():
    cfg = Config()
    cfg.set("accesslog", "-")
    return RegistroDeAcceso(cfg)


def entorno(ruta="/api/v1/salud", consulta=""):
    return {"REQUEST_METHOD": "GET", "PATH_INFO": ruta, "QUERY_STRING": consulta, "REMOTE_ADDR": "10.89.0.2"}


def acceder(caplog, *, cabeceras=None, **kw):
    log = registrador()
    destino = logging.getLogger("gunicorn.access")  # gunicorn decide si propaga: caplog se engancha aquí
    destino.addHandler(caplog.handler)
    resp = SimpleNamespace(status="401 Unauthorized", headers=cabeceras if cabeceras is not None else [("X-Request-ID", ID)])
    try:
        log.access(resp, SimpleNamespace(), entorno(**kw), timedelta(milliseconds=12))
    finally:
        destino.removeHandler(caplog.handler)
    [r] = [r for r in caplog.records if r.name == "gunicorn.access"]
    return json.loads(r.getMessage())


def test_la_linea_de_acceso_es_json_con_el_sobre_comun_y_el_id(caplog):
    linea = acceder(caplog)

    assert linea["solicitud"] == ID and linea["estado"] == 401 and linea["metodo"] == "GET"
    assert linea["ruta"] == "/api/v1/salud" and linea["ip"] == "10.89.0.2" and linea["duracion_ms"] == 12.0
    assert linea["logger"] == "acceso" and linea["nivel"] == "INFO" and "ts" in linea


def test_la_consulta_nunca_se_registra(caplog):
    acceder(caplog, consulta="token=secreto-que-no-debe-salir")

    assert "secreto" not in caplog.text


def test_sin_id_en_la_respuesta_la_linea_sigue_siendo_valida(caplog):
    linea = acceder(caplog, cabeceras=[("Content-Type", "text/plain")])

    assert "solicitud" not in linea and linea["estado"] == 401
