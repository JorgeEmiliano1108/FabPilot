import time
from datetime import datetime, timezone

import jwt
import pytest
from fastapi.testclient import TestClient

from ms_prediccion.arranque.principal import montar
from ms_prediccion.dominio.casos_de_uso import ConsultarRiesgo
from ms_prediccion.dominio.modelos import PuntajeDeRiesgo
from ms_prediccion.adaptadores.salida.modelo_y_almacen import AlmacenEnMemoria
from tests.claves import PARES, publicas, token

CLAVES = publicas("SA-02")


def servicio(cuenta="SA-02", scope="riesgo:leer", pyme=1, **extra):
    return {"Authorization": "Bearer " + token(cuenta, scope=scope, pyme=pyme, **extra)}


@pytest.fixture
def cliente():
    almacen = AlmacenEnMemoria()
    almacen.guardar(PuntajeDeRiesgo(pyme_id=1, maquina_id=7, valor=0.82, umbral=0.7, calculado_en=datetime.now(timezone.utc)))
    return TestClient(montar(ConsultarRiesgo(almacen), CLAVES), raise_server_exceptions=False)


P = {"pyme_id": 1, "maquina_id": 7}


def test_salud_sin_credenciales(cliente):
    assert cliente.get("/v1/salud").json() == {"estado": "ok"}


def test_sa02_consulta_el_riesgo_de_su_pyme(cliente):
    r = cliente.get("/v1/riesgo", params=P, headers=servicio())
    assert r.status_code == 200 and r.json()["valor"] == 0.82
    assert r.json()["calculado_en"].endswith("Z")  # ADR 0016: UTC con sufijo Z


def test_sin_token_es_401(cliente):
    assert cliente.get("/v1/riesgo", params=P).status_code == 401


def test_un_parametro_invalido_es_422_en_problem_json(cliente):
    r = cliente.get("/v1/riesgo", params={"pyme_id": "x", "maquina_id": 7}, headers=servicio())
    assert r.status_code == 422
    assert r.headers["content-type"].startswith("application/problem+json")


def test_el_contrato_no_declara_autenticacion_ni_cuerpo_en_salud(cliente):
    """H-13: /salud es pública y sin cuerpo; declararle 401/403/422 enseña errores que no existen."""
    respuestas = cliente.app.openapi()["paths"]["/v1/salud"]["get"]["responses"]
    assert set(respuestas) == {"200"}


# ADR 0006 v2 / A-1: solo EdDSA, con la pública que indica `kid` y con `sub` igual a `kid`.
RECHAZADOS = {
    "firmado por otra cuenta con kid de SA-02": lambda: servicio(clave=PARES["SA-03"]),
    "sub distinto de kid": lambda: servicio(sub="SA-03"),
    "sin kid": lambda: servicio(kid=False),
    "kid desconocido": lambda: servicio(kid="SA-03"),
    "HS256": lambda: servicio(clave="secreto-cualquiera-de-32-bytes!!", alg="HS256"),
    "alg none": lambda: {"Authorization": "Bearer " + jwt.encode(
        {"sub": "SA-02", "scope": "riesgo:leer", "pyme": 1, "exp": int(time.time()) + 300}, None, algorithm="none", headers={"kid": "SA-02"})},
    "vencido": lambda: servicio(exp=int(time.time()) - 10),
    "sin pyme": lambda: servicio(sin=("pyme",)),
    "pyme texto": lambda: servicio(pyme="1"),
    "pyme booleana": lambda: servicio(pyme=True),
    "sin scope": lambda: servicio(sin=("scope",)),
    "basura": lambda: {"Authorization": "Bearer no-es-un-jwt"},
}


@pytest.mark.parametrize("caso", RECHAZADOS)
def test_token_de_servicio_mal_formado_o_falsificado_es_401(cliente, caso):
    assert cliente.get("/v1/riesgo", params=P, headers=RECHAZADOS[caso]()).status_code == 401


@pytest.mark.parametrize("cabeceras,params", [
    (servicio(scope="otra:cosa"), P),            # alcance equivocado
    (servicio(pyme=2), P),                       # PYME ajena
])
def test_alcance_o_pyme_equivocados_son_403(cliente, cabeceras, params):
    assert cliente.get("/v1/riesgo", params=params, headers=cabeceras).status_code == 403


def test_maquina_sin_puntaje_es_404_con_formato_comun(cliente):
    r = cliente.get("/v1/riesgo", params={**P, "maquina_id": 99}, headers=servicio())
    assert r.status_code == 404 and set(r.json()) == {"type", "title", "status", "detail"}


def test_no_publica_documentacion(cliente):
    assert [cliente.get(u).status_code for u in ("/docs", "/openapi.json")] == [404, 404]
