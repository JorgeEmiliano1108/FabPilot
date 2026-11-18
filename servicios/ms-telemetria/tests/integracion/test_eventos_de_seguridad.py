"""S2 / AU-2 / DT-54 (A09:2025): los 401 y 403 de las rutas de servicio se registran una vez, como una línea JSON en el logger `seguridad`,
sin el token ni las cabeceras. Un token rechazado lleva su `kid` recortado a 40 caracteres (lo manda el cliente). Los 200 y los 404 no se registran."""
import logging

import pytest

from tests.integracion.test_api import PARAMS, con, servicio


@pytest.fixture
def eventos(caplog):
    caplog.set_level(logging.INFO, logger="seguridad")
    return lambda: [r.campos for r in caplog.records if r.name == "seguridad"]   # el envelope lo aplica FormatoJson; aquí se miran los campos


def test_una_peticion_sin_token_se_registra_una_vez(eventos, entorno):
    assert entorno[0].get("/v1/lecturas", params=PARAMS()).status_code == 401
    [e] = eventos()
    assert e["evento"] == "solicitud_denegada" and e["estado"] == 401 and e["metodo"] == "GET" and e["ruta"] == "/v1/lecturas" and "kid" not in e


def test_un_token_rechazado_se_registra_con_el_kid_recortado_y_sin_el_token(eventos, caplog, entorno):
    rechazado = entorno[0].get("/v1/lecturas", params=PARAMS(), headers=con(servicio("SA-02", kid="K" * 100)))
    assert rechazado.status_code == 401
    [e] = eventos()
    assert e["evento"] == "token_de_servicio_rechazado" and e["estado"] == 401 and e["kid"] == "K" * 40
    assert "Bearer" not in caplog.text and "eyJ" not in caplog.text            # ni la cabecera ni ningún fragmento de un JWT


def test_una_cuenta_sin_el_alcance_se_registra_como_403(eventos, entorno):
    assert entorno[0].get("/v1/lecturas", params=PARAMS(), headers=con(servicio("SA-02", scope="otra:cosa"))).status_code == 403
    [e] = eventos()
    assert e["evento"] == "solicitud_denegada" and e["estado"] == 403 and e["ruta"] == "/v1/lecturas"


def test_un_200_y_un_404_no_son_eventos_de_seguridad(eventos, entorno):
    assert entorno[0].get("/v1/lecturas", params=PARAMS(), headers=con(servicio("SA-02"))).status_code == 200
    assert entorno[0].get("/v1/no-existe", headers=con(servicio("SA-02"))).status_code == 404
    assert eventos() == []


def test_un_kid_con_arroba_se_sanea_y_no_llega_al_log(eventos, caplog, entorno):
    rechazado = entorno[0].get("/v1/lecturas", params=PARAMS(), headers=con(servicio("SA-02", kid="a@b")))
    assert rechazado.status_code == 401
    [e] = eventos()
    assert e["kid"] == "a_b" and "@" not in caplog.text


def test_un_429_se_registra_como_limite_de_ritmo(eventos, caplog):
    from fastapi import HTTPException
    from starlette.requests import Request
    from ms_telemetria.adaptadores.entrada.seguridad import registrar_denegacion
    peticion = Request({"type": "http", "method": "GET", "path": "/v1/x", "headers": [], "client": ("127.0.0.1", 1)})
    registrar_denegacion(peticion, HTTPException(429))
    [e] = eventos()
    assert e["evento"] == "limite_de_ritmo" and e["estado"] == 429
    assert [r for r in caplog.records if r.name == "seguridad"][-1].levelname == "WARNING"
