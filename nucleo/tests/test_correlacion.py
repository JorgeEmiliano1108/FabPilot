"""S3 / DT-07: el núcleo acepta o sustituye `X-Request-ID`, lo ecoa y lo pone en sus líneas JSON.

La interfaz que se prueba es la de siempre: una petición HTTP y las líneas `acceso`/`seguridad`. No se inspecciona el middleware.
"""
import logging

import pytest
from django.http import HttpResponse
from django.test import RequestFactory
from rest_framework.test import APIClient

from nucleo_comun.middleware import CorrelacionMiddleware


def lineas(caplog, nombre):
    return [r for r in caplog.records if r.name == nombre]


@pytest.fixture(autouse=True)
def capturar(caplog):
    caplog.set_level(logging.INFO)


def test_un_id_valido_se_ecoa_y_se_registra(db, caplog):
    r = APIClient().get("/api/v1/salud", HTTP_X_REQUEST_ID="cliente-123")
    assert r.status_code == 200 and r["X-Request-ID"] == "cliente-123"
    [acceso] = lineas(caplog, "acceso")
    assert acceso.request_id == "cliente-123" and acceso.campos["estado"] == 200
    assert acceso.campos["ruta"] == "/api/v1/salud" and acceso.campos["metodo"] == "GET"


@pytest.mark.parametrize("valor", ['"><script>', "corto", "x" * 65, "a b"])
def test_un_id_invalido_se_sustituye_por_32_hex(valor, caplog):
    r = APIClient().get("/api/v1/no-existe", HTTP_X_REQUEST_ID=valor)
    identificador = r["X-Request-ID"]
    assert len(identificador) == 32 and all(c in "0123456789abcdef" for c in identificador)
    [acceso] = lineas(caplog, "acceso")
    assert acceso.request_id == identificador and valor not in caplog.text


def test_sin_cabecera_se_genera_uno(caplog):
    r = APIClient().get("/api/v1/no-existe")
    assert len(r["X-Request-ID"]) == 32
    assert lineas(caplog, "acceso")[0].request_id == r["X-Request-ID"]


def test_dos_peticiones_no_comparten_id():
    c = APIClient()
    assert c.get("/api/v1/no-existe")["X-Request-ID"] != c.get("/api/v1/no-existe")["X-Request-ID"]


def test_un_401_deja_acceso_y_seguridad_con_el_mismo_id(caplog):
    r = APIClient().get("/api/v1/maquinas/", HTTP_X_REQUEST_ID="peticion401")
    assert r.status_code == 401 and r["X-Request-ID"] == "peticion401"
    [acceso] = lineas(caplog, "acceso")
    [seguridad] = lineas(caplog, "seguridad")
    assert acceso.request_id == seguridad.request_id == "peticion401"
    assert acceso.campos["estado"] == 401 and seguridad.campos["evento"] == "solicitud_denegada"


def test_un_404_lleva_cabecera_y_no_es_evento_de_seguridad(caplog):
    r = APIClient().get("/api/v1/no-existe")
    assert r.status_code == 404 and "X-Request-ID" in r
    assert len(lineas(caplog, "acceso")) == 1 and lineas(caplog, "seguridad") == []


def test_la_query_no_llega_al_log(caplog):
    APIClient().get("/api/v1/no-existe?email=persona@ejemplo.com")
    [acceso] = lineas(caplog, "acceso")
    assert acceso.campos["ruta"] == "/api/v1/no-existe" and "persona@ejemplo.com" not in caplog.text


def test_un_500_controlado_lleva_cabecera_y_linea(caplog):
    def respuesta(_request):
        return HttpResponse(status=500)

    r = CorrelacionMiddleware(respuesta)(RequestFactory().get("/roto", HTTP_X_REQUEST_ID="peticion500"))
    assert r.status_code == 500 and r["X-Request-ID"] == "peticion500"
    [acceso] = lineas(caplog, "acceso")
    assert acceso.campos["estado"] == 500 and acceso.request_id == "peticion500"


def test_el_middleware_va_primero():
    from django.conf import settings
    assert settings.MIDDLEWARE[0] == "nucleo_comun.middleware.CorrelacionMiddleware"
    assert settings.LOGGING["loggers"]["acceso"]["level"] == "INFO"
