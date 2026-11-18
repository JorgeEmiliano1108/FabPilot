"""S3 / DT-07: el adaptador ASGI fija el contexto, ecoa la cabecera y deja una línea de acceso.

Se prueba con ASGI puro, sin FastAPI: el adaptador no depende del framework.
"""
import asyncio
import json
import logging

import pytest

from observabilidad import registro
from observabilidad.asgi import Correlacion


def peticion(cabeceras=(), ruta="/x"):
    """Ejecuta una petición ASGI y devuelve los mensajes de respuesta y lo que vio la app."""
    vistos = []
    enviados = []

    async def recibir():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def enviar(mensaje):
        enviados.append(mensaje)

    async def interna(scope, receive, send):
        vistos.append(registro.actual())
        await send({"type": "http.response.start", "status": 200, "headers": [(b"x-request-id", b"lo-que-ponga-la-app")]})
        await send({"type": "http.response.body", "body": b"ok"})

    asyncio.run(Correlacion(interna)({"type": "http", "method": "GET", "path": ruta, "headers": list(cabeceras)}, recibir, enviar))
    return enviados, vistos


def cabecera(enviados):
    [inicio] = [m for m in enviados if m["type"] == "http.response.start"]
    valores = [v for k, v in inicio["headers"] if k.lower() == b"x-request-id"]
    assert len(valores) == 1
    return valores[0].decode("ascii")


def test_sin_cabecera_se_genera_un_id_y_la_app_lo_ve():
    enviados, vistos = peticion()
    assert len(vistos[0]) == 32 and cabecera(enviados) == vistos[0]


def test_una_cabecera_valida_se_conserva_y_se_ecoa():
    enviados, vistos = peticion([(b"x-request-id", b"cliente-123")])
    assert vistos[0] == "cliente-123" and cabecera(enviados) == "cliente-123"


@pytest.mark.parametrize("valor", [b'"><script>', b"a\nb", b"corto", b"x" * 65, b"\xff\xfe"])
def test_una_cabecera_invalida_se_sustituye(valor):
    enviados, vistos = peticion([(b"x-request-id", valor)])
    assert len(vistos[0]) == 32 and cabecera(enviados) == vistos[0]


def test_dos_peticiones_no_comparten_id():
    _, primera = peticion()
    _, segunda = peticion()
    assert primera[0] != segunda[0]
    assert registro.actual() is None


def test_la_app_puede_poner_su_cabecera_pero_el_adaptador_deja_una_sola():
    enviados, _ = peticion([(b"x-request-id", b"cliente-123")])
    assert cabecera(enviados) == "cliente-123"


def test_un_500_deja_linea_de_acceso_y_no_se_traga_la_excepcion(caplog):
    caplog.set_level(logging.INFO)

    async def rompe(scope, receive, send):
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        asyncio.run(Correlacion(rompe)({"type": "http", "method": "GET", "path": "/roto", "headers": []}, _recibir, _enviar))
    [linea] = [r for r in caplog.records if r.name == "acceso"]
    datos = json.loads(registro.FormatoJson().format(linea))
    assert datos["estado"] == 500 and datos["ruta"] == "/roto" and len(datos["request_id"]) == 32


def test_una_respuesta_que_no_es_http_no_se_toca():
    vistos = []

    async def websocket(scope, receive, send):
        vistos.append(registro.actual())

    asyncio.run(Correlacion(websocket)({"type": "websocket", "path": "/ws"}, _recibir, _enviar))
    assert vistos == [None]


async def _recibir():
    return {"type": "http.request", "body": b"", "more_body": False}


async def _enviar(_mensaje):
    pass
