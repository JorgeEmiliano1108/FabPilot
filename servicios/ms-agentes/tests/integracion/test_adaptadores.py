import uuid
from datetime import datetime, timezone

import httpx
import jwt

from ms_agentes.adaptadores.salida.clientes_http import ClientePrediccion, ClienteTelemetria, NucleoPendiente
from ms_agentes.adaptadores.salida.modelo_y_trazas import ModeloNoConfigurado, TrazadorLangSmith

from tests.claves import PARES

CLAVE = PARES["SA-02"]


def http(m):
    return httpx.Client(base_url="http://x", transport=httpx.MockTransport(m), follow_redirects=False)


def test_t01_usa_token_de_sa02_con_alcance_de_lectura_y_pyme():
    vistas = []

    def m(req):
        vistas.append(req)
        return httpx.Response(200, json=[{"id": "L-1", "marca_de_tiempo": "2026-10-25T14:00:00Z", "valores": {"a": 1.0}}])
    r = ClienteTelemetria("http://x", CLAVE, http(m)).leer(1, 7, datetime(2026, 10, 24, tzinfo=timezone.utc), datetime(2026, 10, 25, tzinfo=timezone.utc))
    tk = vistas[0].headers["authorization"].split()[1]
    assert {k: jwt.get_unverified_header(tk)[k] for k in ("alg", "kid")} == {"alg": "EdDSA", "kid": "SA-02"}  # B9
    d = jwt.decode(tk, CLAVE.public_key(), algorithms=["EdDSA"])
    assert r[0].id == "L-1" and (d["sub"], d["scope"], d["pyme"]) == ("SA-02", "lecturas:leer", 1)


def test_t02_devuelve_none_si_no_hay_puntaje():
    assert ClientePrediccion("http://x", CLAVE, http(lambda r: httpx.Response(404, json={"detalle": "x"}))).consultar(1, 7) is None


def test_t03_t04_t05_fallan_de_forma_explicita_mientras_no_exista_c03():
    n = NucleoPendiente()
    for llamar in (lambda: n.leer(1, 7, datetime.now()), lambda: n.buscar(1, "x"), lambda: n.crear(1, 1, 1, 1)):
        try:
            llamar()
        except NotImplementedError as e:
            assert "C-03" in str(e)
        else:
            raise AssertionError("debía fallar")


def test_el_modelo_no_configurado_no_inventa_nada():
    for llamar in (lambda: ModeloNoConfigurado().diagnosticar({}), lambda: ModeloNoConfigurado().elegir_repuesto({}, [])):
        try:
            llamar()
        except RuntimeError as e:
            assert "D-05" in str(e)
        else:
            raise AssertionError("debía fallar")


def test_trazador_langsmith_envia_solo_lo_que_recibe():
    enviado = {}

    class Cliente:
        def create_run(self, **kw):
            enviado.update(kw)
    t = uuid.uuid4().hex
    TrazadorLangSmith(Cliente()).registrar({"traza_id": t, "pyme_id": 1, "maquina_id": 7, "alerta_id": 42, "estado": "completo", "pasos": 7})
    assert enviado["inputs"] == {"pyme_id": 1, "maquina_id": 7, "alerta_id": 42} and enviado["outputs"]["estado"] == "completo"
    assert str(enviado["id"]) == str(uuid.UUID(t))


def test_las_llamadas_internas_propagan_el_request_id():
    from ms_agentes.adaptadores.observabilidad import contexto
    vistas = []

    def m(req):
        vistas.append(req)
        return httpx.Response(200, json={"valor": 0.82, "umbral": 0.7} if req.url.path == "/v1/riesgo" else [])

    with contexto("peticion123"):
        ClienteTelemetria("http://x", CLAVE, http(m)).leer(1, 7, datetime(2026, 10, 24, tzinfo=timezone.utc), datetime(2026, 10, 25, tzinfo=timezone.utc))
        ClientePrediccion("http://x", CLAVE, http(m)).consultar(1, 7)
    assert [v.headers["x-request-id"] for v in vistas] == ["peticion123", "peticion123"]
