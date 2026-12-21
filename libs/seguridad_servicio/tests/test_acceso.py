"""DT-82: la línea de acceso es JSON, comparte el sobre del registro de seguridad y lleva el ID de la solicitud."""
import asyncio
import json
import logging
from types import SimpleNamespace

import pytest

from seguridad_servicio.correlacion import acceso, middleware_de_correlacion

ID = "ab" * 16


@pytest.fixture(autouse=True)
def capturar(caplog):
    """`acceso` no propaga (evita duplicar líneas), así que `caplog` se engancha a él directamente."""
    acceso.addHandler(caplog.handler)
    yield
    acceso.removeHandler(caplog.handler)


def atender(ruta="/v1/cosa", consulta="", id_=ID, estado=200):
    """Pasa una petición falsa por el middleware y devuelve la respuesta."""
    cabeceras = {"x-request-id": id_} if id_ else {}
    peticion = SimpleNamespace(headers=cabeceras, method="GET", url=SimpleNamespace(path=ruta, query=consulta),
                               client=SimpleNamespace(host="10.0.0.9"))

    async def siguiente(_):
        return SimpleNamespace(status_code=estado, headers={})

    return asyncio.run(middleware_de_correlacion(peticion, siguiente))


def lineas(caplog):
    return [json.loads(r.getMessage()) for r in caplog.records if r.name == "acceso"]


def test_cada_peticion_deja_una_linea_json_con_el_id_y_el_sobre_comun(caplog):
    with caplog.at_level(logging.INFO, logger="acceso"):
        respuesta = atender()

    [linea] = lineas(caplog)
    assert respuesta.headers["X-Request-ID"] == ID
    assert linea["solicitud"] == ID and linea["estado"] == 200 and linea["metodo"] == "GET"
    assert linea["ruta"] == "/v1/cosa" and linea["logger"] == "acceso" and linea["nivel"] == "INFO" and linea["ip"] == "10.0.0.9"
    assert "ts" in linea and linea["duracion_ms"] >= 0


def test_la_consulta_nunca_se_registra(caplog):
    with caplog.at_level(logging.INFO, logger="acceso"):
        atender(consulta="token=secreto-que-no-debe-salir")

    assert "secreto" not in caplog.text


def test_un_id_con_comillas_no_puede_falsificar_otra_linea(caplog):
    with caplog.at_level(logging.INFO, logger="acceso"):
        atender(id_='x", "estado": 999, "evento": "falso')

    [linea] = lineas(caplog)
    assert linea["estado"] == 200 and linea["evento"] == "acceso" and linea["solicitud"].startswith('x", "estado"')
