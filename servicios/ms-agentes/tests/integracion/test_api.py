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

    def ejecutar(ctx, traza_id=None):
        visto.append(ctx)
        return ResultadoDeEjecucion(diagnostico=Diagnostico(estado=EstadoDiagnostico.SIN_EVIDENCIA_SUFICIENTE), pasos=4, traza_id=traza_id or "t")

    def lanzar(func):
        func()  # prueba síncrona: el grafo termina antes de devolver, pero la API ya aceptó

    c = TestClient(montar(ejecutar, CLAVES, lanzar=lanzar), raise_server_exceptions=False)
    c.visto = visto
    return c


def _cliente_con_interruptor(habilitado, *, responder=None, lanzar=None, claves=None):
    ejecutados = []

    def ejecutar(ctx, traza_id=None):
        ejecutados.append((ctx, traza_id))

    c = TestClient(montar(ejecutar, claves or CLAVES, lanzar=lanzar or (lambda f: f()), responder=responder,
                          esta_habilitado=lambda: habilitado[0]), raise_server_exceptions=False)
    return c, ejecutados


def test_interruptor_apagado_no_ejecuta_el_grafo_y_devuelve_estado_claro():
    """WP-06 / DT-44: con el interruptor apagado no se lanza trabajo ni se llama al modelo."""
    habilitado = [False]
    lanzados = []
    cliente, ejecutados = _cliente_con_interruptor(habilitado, lanzar=lanzados.append)

    r = cliente.post(URL, json=CUERPO, headers=cab())

    assert r.status_code == 503
    assert "deshabilitado" in r.json()["detail"]
    assert ejecutados == [] and lanzados == []


def test_interruptor_se_lee_en_cada_peticion_y_la_salud_sigue_viva():
    habilitado = [False]
    cliente, ejecutados = _cliente_con_interruptor(habilitado)

    assert cliente.get("/v1/salud").json()["agentes_habilitados"] is False
    assert cliente.post(URL, json=CUERPO, headers=cab()).status_code == 503
    habilitado[0] = True  # cambio sin redesplegar: la siguiente petición ya entra
    assert cliente.post(URL, json=CUERPO, headers=cab()).status_code == 202
    assert len(ejecutados) == 1
    assert cliente.get("/v1/salud").json()["agentes_habilitados"] is True


def test_interruptor_apagado_cierra_tambien_la_conversacion():
    """ADR 0052: el interruptor cubre las dos rutas que llegan al modelo."""
    llamadas = []

    def responder(ctx, traza_id=None):
        llamadas.append(ctx)
        return type("R", (), {"estado": type("E", (), {"value": "ok"})(), "respuesta": "x",
                              "citas": [], "traza_id": traza_id or "t"})()

    habilitado = [False]
    cliente, _ = _cliente_con_interruptor(habilitado, responder=responder,
                                         claves=publicas("SA-01", "SA-02"))
    cuerpo = {"pyme_id": 1, "maquina_id": 7, "pregunta": "¿qué pasa?"}

    r = cliente.post("/v1/conversaciones", json=cuerpo, headers=cab("SA-02", scope="conversacion:escribir"))

    assert r.status_code == 503
    assert llamadas == []


def test_django_inicia_un_diagnostico_para_su_pyme(cliente):
    r = cliente.post(URL, json=CUERPO, headers=cab())
    assert r.status_code == 202
    datos = r.json()
    assert datos["estado"] == "en_proceso" and datos["alerta_id"] == 42
    assert len(datos["traza_id"]) == 32 and len(cliente.visto) == 1


def test_la_respuesta_no_espera_a_que_el_grafo_termine():
    ejecutados = []

    def ejecutar(ctx, traza_id=None):
        ejecutados.append((ctx, traza_id))

    lanzados = []
    c = TestClient(montar(ejecutar, CLAVES, lanzar=lanzados.append), raise_server_exceptions=False)

    r = c.post(URL, json=CUERPO, headers=cab())

    assert r.status_code == 202 and ejecutados == []
    assert len(lanzados) == 1
    lanzados[0]()  # el trabajo diferido se ejecuta después
    assert len(ejecutados) == 1 and ejecutados[0][1] == r.json()["traza_id"]


def test_sin_token_es_401(cliente):
    assert cliente.post(URL, json=CUERPO).status_code == 401


def test_un_cuerpo_invalido_es_422_en_problem_json(cliente):
    r = cliente.post(URL, json={"pyme_id": 1, "maquina_id": "no-entero", "alerta_id": 42}, headers=cab())
    assert r.status_code == 422
    assert r.headers["content-type"].startswith("application/problem+json")


def test_el_contrato_no_declara_autenticacion_ni_cuerpo_en_salud(cliente):
    """H-13: /salud es pública y sin cuerpo; declararle 401/403/422 enseña errores que no existen."""
    respuestas = cliente.app.openapi()["paths"]["/v1/salud"]["get"]["responses"]
    assert set(respuestas) == {"200"}


def test_la_respuesta_devuelve_el_identificador_de_la_solicitud(cliente):
    r = cliente.get("/v1/salud", headers={"X-Request-ID": "abc-123"})
    assert r.headers["X-Request-ID"] == "abc-123"


def test_el_identificador_llega_al_proceso_interno():
    from ms_agentes.correlacion import cabecera_de_correlacion

    vistos = []

    def ejecutar(ctx, traza_id=None):
        vistos.append(cabecera_de_correlacion())
        return ResultadoDeEjecucion(diagnostico=Diagnostico(estado=EstadoDiagnostico.SIN_EVIDENCIA_SUFICIENTE), pasos=4, traza_id=traza_id or "t")

    c = TestClient(montar(ejecutar, CLAVES, lanzar=lambda func: func()), raise_server_exceptions=False)
    r = c.post(URL, json=CUERPO, headers={**cab(), "X-Request-ID": "abc-123"})
    assert r.status_code == 202 and vistos == [{"X-Request-ID": "abc-123"}]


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
