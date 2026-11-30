import time

import jwt
import pytest
from fastapi.testclient import TestClient

from ms_agentes.arranque.principal import montar
from ms_agentes.dominio.modelos import Diagnostico, EstadoDiagnostico, ResultadoDeEjecucion
from tests.claves import PARES, publicas, token

CLAVES = publicas("SA-01")
URL = "/v1/diagnosticos"
CUERPO = {"pyme_id": 1, "maquina_id": 7, "alerta_id": 42}


def cab(cuenta="SA-01", scope="diagnosticos:iniciar", pyme=1, **extra):
    return {"Authorization": "Bearer " + token(cuenta, scope=scope, pyme=pyme, **extra)}


@pytest.fixture
def cliente():
    visto = []

    def ejecutar(ctx):
        visto.append(ctx)
        return ResultadoDeEjecucion(diagnostico=Diagnostico(estado=EstadoDiagnostico.SIN_EVIDENCIA_SUFICIENTE), pasos=4, traza_id="t")
    c = TestClient(montar(ejecutar, CLAVES), raise_server_exceptions=False)
    c.visto = visto
    return c


def test_django_inicia_un_diagnostico_para_su_pyme(cliente):
    r = cliente.post(URL, json=CUERPO, headers=cab())
    assert r.status_code == 200 and r.json()["diagnostico"]["estado"] == "sin_evidencia_suficiente" and len(cliente.visto) == 1


def test_sin_token_es_401(cliente):
    assert cliente.post(URL, json=CUERPO).status_code == 401


def test_la_respuesta_devuelve_el_identificador_de_la_solicitud(cliente):
    r = cliente.get("/v1/salud", headers={"X-Request-ID": "abc-123"})
    assert r.headers["X-Request-ID"] == "abc-123"


def test_el_identificador_llega_al_proceso_interno():
    from ms_agentes.correlacion import cabecera_de_correlacion

    vistos = []

    def ejecutar(ctx):
        vistos.append(cabecera_de_correlacion())
        return ResultadoDeEjecucion(diagnostico=Diagnostico(estado=EstadoDiagnostico.SIN_EVIDENCIA_SUFICIENTE), pasos=4, traza_id="t")

    c = TestClient(montar(ejecutar, CLAVES), raise_server_exceptions=False)
    r = c.post(URL, json=CUERPO, headers={**cab(), "X-Request-ID": "abc-123"})
    assert r.status_code == 200 and vistos == [{"X-Request-ID": "abc-123"}]


# ADR 0006 v2 / A-1: solo EdDSA, con la pública que indica `kid` y con `sub` igual a `kid`. Ninguno ejecuta el diagnóstico.
RECHAZADOS = {
    "firmado por otra cuenta con kid de SA-01": lambda: cab(clave=PARES["SA-02"]),
    "sub distinto de kid": lambda: cab(sub="SA-02"),
    "sin kid": lambda: cab(kid=False),
    "kid desconocido": lambda: cab(kid="SA-02"),
    "HS256": lambda: cab(clave="secreto-cualquiera-de-32-bytes!!", alg="HS256"),
    "alg none": lambda: {"Authorization": "Bearer " + jwt.encode(
        {"sub": "SA-01", "scope": "diagnosticos:iniciar", "pyme": 1, "exp": int(time.time()) + 300}, None, algorithm="none", headers={"kid": "SA-01"})},
    "vencido": lambda: cab(exp=int(time.time()) - 10),
    "sin pyme": lambda: cab(sin=("pyme",)),
    "pyme texto": lambda: cab(pyme="1"),
    "pyme booleana": lambda: cab(pyme=True),
    "sin scope": lambda: cab(sin=("scope",)),
    "basura": lambda: {"Authorization": "Bearer no-es-un-jwt"},
}


@pytest.mark.parametrize("caso", RECHAZADOS)
def test_token_de_servicio_mal_formado_o_falsificado_es_401_y_no_ejecuta(cliente, caso):
    assert cliente.post(URL, json=CUERPO, headers=RECHAZADOS[caso]()).status_code == 401 and cliente.visto == []


@pytest.mark.parametrize("cabeceras", [cab(scope="otra:cosa"), cab(pyme=2)])
def test_alcance_o_pyme_distintos_son_403_y_no_ejecutan(cliente, cabeceras):
    assert cliente.post(URL, json=CUERPO, headers=cabeceras).status_code == 403 and cliente.visto == []


def test_el_cuerpo_no_admite_campos_extra(cliente):
    assert cliente.post(URL, json={**CUERPO, "aprobar": True}, headers=cab()).status_code == 422


def test_sin_documentacion_publica(cliente):
    assert [cliente.get(u).status_code for u in ("/docs", "/openapi.json")] == [404, 404]
