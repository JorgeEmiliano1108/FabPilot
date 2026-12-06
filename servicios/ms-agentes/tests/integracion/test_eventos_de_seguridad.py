"""S2 / AU-2 / DT-54 (A09:2025): los 401 y 403 de las rutas de servicio se registran una vez, como una línea JSON en el logger `seguridad`,
sin el token ni las cabeceras. Un token rechazado lleva su `kid` recortado a 40 caracteres (lo manda el cliente). Los 2xx y los 404 no se registran."""
import json
import logging

import pytest

from tests.integracion.test_api import CUERPO, URL, cab


@pytest.fixture
def eventos(caplog):
    caplog.set_level(logging.INFO, logger="seguridad")
    return lambda: [json.loads(r.getMessage()) for r in caplog.records if r.name == "seguridad"]   # cada registro es una línea JSON válida


def test_una_peticion_sin_token_se_registra_una_vez(eventos, cliente):
    assert cliente.post(URL, json=CUERPO).status_code == 401
    [e] = eventos()
    assert e["evento"] == "solicitud_denegada" and e["estado"] == 401 and e["metodo"] == "POST" and e["ruta"] == "/v1/diagnosticos" and "kid" not in e


def test_el_evento_lleva_el_identificador_de_la_solicitud(eventos, cliente):
    cliente.post(URL, json=CUERPO, headers={"X-Request-ID": "abc-123"})
    [e] = eventos()
    assert e["solicitud"] == "abc-123"


def test_un_token_rechazado_se_registra_con_el_kid_recortado_y_sin_el_token(eventos, caplog, cliente):
    rechazado = cliente.post(URL, json=CUERPO, headers=cab(kid="K" * 100))
    assert rechazado.status_code == 401
    [e] = eventos()
    assert e["evento"] == "token_de_servicio_rechazado" and e["estado"] == 401 and e["kid"] == "K" * 40
    assert "Bearer" not in caplog.text and "eyJ" not in caplog.text            # ni la cabecera ni ningún fragmento de un JWT


def test_una_cuenta_sin_el_alcance_se_registra_como_403(eventos, cliente):
    assert cliente.post(URL, json=CUERPO, headers=cab(scope="otra:cosa")).status_code == 403
    [e] = eventos()
    assert e["evento"] == "solicitud_denegada" and e["estado"] == 403 and e["ruta"] == "/v1/diagnosticos"


def test_un_202_y_un_404_no_son_eventos_de_seguridad(eventos, cliente):
    assert cliente.post(URL, json=CUERPO, headers=cab()).status_code == 202
    assert cliente.post("/v1/no-existe", json=CUERPO, headers=cab()).status_code == 404
    assert eventos() == []


def test_un_kid_con_arroba_se_sanea_y_no_llega_al_log(eventos, caplog, cliente):
    """WP-01b/S4: capacidades portadas de `area/observabilidad` sin perder la correlación de `area/app`."""
    rechazado = cliente.post(URL, json=CUERPO, headers=cab(kid="a@b"))
    assert rechazado.status_code == 401
    [e] = eventos()
    assert e["kid"] == "a_b" and "@" not in caplog.text


def test_un_429_se_registra_como_limite_de_ritmo(eventos, caplog):
    from fastapi import HTTPException
    from starlette.requests import Request
    from ms_agentes.adaptadores.entrada.seguridad import registrar_denegacion
    peticion = Request({"type": "http", "method": "GET", "path": "/v1/x", "headers": [], "client": ("127.0.0.1", 1)})
    registrar_denegacion(peticion, HTTPException(429))
    [e] = eventos()
    assert e["evento"] == "limite_de_ritmo" and e["estado"] == 429
    assert [r for r in caplog.records if r.name == "seguridad"][-1].levelname == "WARNING"
