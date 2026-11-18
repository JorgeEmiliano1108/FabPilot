"""S3 / DT-07, DT-82: un `request_id` validado, un envelope JSON y una cabecera saliente.

La interfaz es pequeña: `normalizar`, `contexto`, `actual`, `cabecera_saliente`, `acceso`, `evento` y `FormatoJson`.
Estas pruebas no miran el `ContextVar` ni el `json.dumps`: miran lo que ve el llamador.
"""
import json
import logging

import pytest

from observabilidad import registro


VALIDOS = ["abc12345", "a" * 64, "4f2a9c0d1e8b7a6f5e4d3c2b1a098765", "cliente-123"]


@pytest.fixture(autouse=True)
def capturar_info(caplog):
    caplog.set_level(logging.INFO)


@pytest.mark.parametrize("valor", VALIDOS)
def test_un_id_valido_se_conserva(valor):
    assert registro.normalizar(valor) == valor


@pytest.mark.parametrize("valor", [None, "", "abc1234", "a" * 65, '"><script>', "a\nb", "ábc12345", "a b", "a/b", "a@b"])
def test_un_id_invalido_se_sustituye_por_32_hex(valor):
    nuevo = registro.normalizar(valor)
    assert len(nuevo) == 32 and all(c in "0123456789abcdef" for c in nuevo)


def test_el_contexto_anidado_restaura_el_anterior():
    assert registro.actual() is None
    with registro.contexto("padre1234"):
        assert registro.actual() == "padre1234"
        with registro.contexto("hijo12345"):
            assert registro.actual() == "hijo12345"
        assert registro.actual() == "padre1234"
    assert registro.actual() is None


def test_la_cabecera_saliente_solo_existe_dentro_de_una_peticion():
    assert registro.cabecera_saliente() == {}
    with registro.contexto("peticion1"):
        assert registro.cabecera_saliente() == {"X-Request-ID": "peticion1"}


def test_el_envelope_lleva_ts_nivel_logger_request_id_y_evento(caplog):
    with registro.contexto("peticion1"):
        registro.evento("solicitud_denegada", estado=401)
    datos = _ultimo(caplog)
    assert datos["nivel"] == "WARNING" and datos["logger"] == "seguridad"
    assert datos["request_id"] == "peticion1" and datos["evento"] == "solicitud_denegada" and datos["estado"] == 401
    assert "ts" in datos


def test_un_campo_no_puede_pisar_el_envelope():
    registro_formateado = logging.LogRecord("seguridad", logging.WARNING, __file__, 1, "x", None, None)
    registro_formateado.campos = {"evento": "prueba", "nivel": "FALSO", "logger": "otro", "ts": "ayer", "request_id": "falso"}
    datos = json.loads(registro.FormatoJson().format(registro_formateado))
    assert datos["nivel"] == "WARNING" and datos["logger"] == "seguridad" and datos["ts"] != "ayer" and "request_id" not in datos


def test_el_acceso_es_info_y_no_lleva_query_ni_cuerpo(caplog):
    with registro.contexto("peticion1"):
        registro.acceso("GET", "/api/v1/salud", 200, 3.25)
    datos = _ultimo(caplog)
    assert datos["nivel"] == "INFO" and datos["logger"] == "acceso"
    assert datos["evento"] == "acceso" and datos["estado"] == 200 and datos["duracion_ms"] == 3.25
    assert datos["ruta"] == "/api/v1/salud" and "?" not in json.dumps(datos)


def test_el_acceso_recorta_metodo_y_ruta(caplog):
    with registro.contexto("peticion1"):
        registro.acceso("G" * 100, "/" + "x" * 2000, 404, 1)
    datos = _ultimo(caplog)
    assert len(datos["metodo"]) == 16 and len(datos["ruta"]) == 512


def test_el_formato_escapa_saltos_de_linea():
    registro_formateado = logging.LogRecord("seguridad", logging.WARNING, __file__, 1, "x", None, None)
    registro_formateado.campos = {"evento": "prueba", "kid": "linea1\nlinea2 á", "objeto": object}
    salida = registro.FormatoJson().format(registro_formateado)
    assert "\n" not in salida and json.loads(salida)["kid"] == "linea1\nlinea2 á"


def test_un_kid_se_sanea_y_se_recorta():
    assert registro.sanear_identificador("a@b\nc") == "a_b_c"
    assert registro.sanear_identificador("K" * 100) == "K" * 40
    assert registro.sanear_identificador(None) is None


def test_configurar_registro_es_aditivo_e_idempotente():
    raiz = logging.getLogger()
    antes = list(raiz.handlers)
    uvicorn = logging.getLogger("uvicorn.error")
    access = logging.getLogger("uvicorn.access")
    estado = (uvicorn.handlers, uvicorn.propagate, uvicorn.level, access.disabled)
    try:
        registro.configurar_registro()
        registro.configurar_registro()
        nuestros = [h for h in raiz.handlers if isinstance(h.formatter, registro.FormatoJson)]
        assert len(nuestros) == 1
        assert logging.getLogger("seguridad").level == logging.INFO
        assert logging.getLogger("acceso").level == logging.INFO
        assert access.disabled and uvicorn.propagate and uvicorn.handlers == []
    finally:
        raiz.handlers[:] = antes
        uvicorn.handlers, uvicorn.propagate, uvicorn.level, access.disabled = estado


def _ultimo(caplog):
    registro_formateado = [r for r in caplog.records if r.name in ("seguridad", "acceso")][-1]
    return json.loads(registro.FormatoJson().format(registro_formateado))
