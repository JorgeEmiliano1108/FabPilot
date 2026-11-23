import uuid
from datetime import date
from datetime import datetime, timezone

import httpx
import jwt

from ms_agentes.adaptadores.salida.clientes_http import ClienteNucleo, ClientePrediccion, ClienteTelemetria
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
    d = jwt.decode(tk, CLAVE.public_key(), algorithms=["EdDSA"], audience="fabpilot")
    assert r[0].id == "L-1" and (d["sub"], d["scope"], d["pyme"]) == ("SA-02", "lecturas:leer", 1)


def test_t02_devuelve_none_si_no_hay_puntaje():
    assert ClientePrediccion("http://x", CLAVE, http(lambda r: httpx.Response(404, json={"detalle": "x"}))).consultar(1, 7) is None


def test_t03_t04_t05_cliente_nucleo_usa_los_alcances_y_la_pyme_del_token():
    vistos = []

    def responder(req):
        vistos.append(jwt.decode(req.headers["authorization"].split()[1], CLAVE.public_key(), algorithms=["EdDSA"], audience="fabpilot"))
        if req.url.path.endswith("/paros/"):
            return httpx.Response(200, json=[])
        if req.url.path.endswith("/repuestos/"):
            return httpx.Response(200, json=[])
        return httpx.Response(201, json={"id": "B-1"})

    c = ClienteNucleo("http://x", CLAVE, http(responder))
    assert c.leer(1, 7, datetime.now()) == []
    assert c.buscar(1, "rodamiento") == []
    assert c.crear(1, 42, 5, 2) == "B-1"
    assert [(d["sub"], d["pyme"]) for d in vistos] == [("SA-02", 1)] * 3
    assert [d["scope"] for d in vistos] == ["paros:leer", "repuestos:buscar", "borradores:crear"]


def test_t06_perfil_usa_alcance_maquinas_leer_y_convierte_componentes():
    vistos = []

    def responder(req):
        vistos.append(jwt.decode(req.headers["authorization"].split()[1], CLAVE.public_key(), algorithms=["EdDSA"], audience="fabpilot"))
        return httpx.Response(200, json={
            "id": 7, "nombre": "Torno CNC 03", "tipo": "torno", "fabricante": "Haas", "modelo": "ST-20",
            "fecha_puesta_en_marcha": "2024-11-23", "horas_de_operacion": 1000.5,
            "componentes": [{"id": 1, "nombre": "Rodamiento husillo", "marca": "SKF", "modelo": "6205",
                             "fecha_instalacion": "2025-01-01", "horas_al_instalar": 200.0,
                             "vida_util_horas": 2000.0, "intervalo_mantenimiento_horas": None}],
        })

    p = ClienteNucleo("http://x", CLAVE, http(responder)).leer_perfil(1, 7)
    assert (p.fabricante, p.modelo, p.horas_de_operacion, p.fecha_puesta_en_marcha) == ("Haas", "ST-20", 1000.5, date(2024, 11, 23))
    c = p.componentes[0]
    assert (c.marca, c.vida_util_horas, c.intervalo_mantenimiento_horas) == ("SKF", 2000.0, None)
    assert (vistos[0]["scope"], vistos[0]["pyme"]) == ("maquinas:leer", 1)


def test_t06_sin_ficha_devuelve_none_y_no_un_perfil_vacio():
    assert ClienteNucleo("http://x", CLAVE, http(lambda r: httpx.Response(404, json={"detalle": "x"}))).leer_perfil(1, 99) is None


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


def test_un_error_http_de_un_servicio_no_cruza_los_puertos_de_agente():
    """DT-27 / TL-4: un 503 de C-06 se traduce a error de dominio, nunca `httpx.HTTPStatusError`."""
    import pytest
    from ms_agentes.dominio.errores import ServidorNoDisponible

    c = ClienteTelemetria("http://x", CLAVE, http(lambda r: httpx.Response(503)))
    with pytest.raises(ServidorNoDisponible) as e:
        c.leer(1, 7, datetime(2026, 10, 24, tzinfo=timezone.utc), datetime(2026, 10, 25, tzinfo=timezone.utc))
    assert e.value.servicio == "C-06" and e.value.estado == 503


def test_el_limite_de_lecturas_viaja_en_la_peticion_de_agente():
    """DT-27: T-01 pide su propio límite a C-06 en vez de aceptar el 1000 por defecto."""
    vistos = []

    def m(req):
        vistos.append(req)
        return httpx.Response(200, json=[])

    ClienteTelemetria("http://x", CLAVE, http(m)).leer(
        1, 7, datetime(2026, 10, 24, tzinfo=timezone.utc), datetime(2026, 10, 25, tzinfo=timezone.utc), limite=5000)
    assert vistos[0].url.params["limite"] == "5000"
