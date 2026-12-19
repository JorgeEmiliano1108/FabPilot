import uuid
from datetime import datetime, timezone

import httpx
import jwt

from ms_agentes.adaptadores.salida.clientes_http import ClienteNucleo, ClientePrediccion, ClienteTelemetria
from ms_agentes.adaptadores.salida.modelo_y_trazas import TrazadorLangSmith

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
    d = jwt.decode(tk, CLAVE.public_key(), algorithms=["EdDSA"], options={"verify_aud": False})
    assert r[0].id == "L-1" and (d["sub"], d["scope"], d["pyme"]) == ("SA-02", "lecturas:leer", 1)
    assert vistas[0].url.params["limite"] == "5000"  # DT-27


def test_t02_devuelve_none_si_no_hay_puntaje():
    assert ClientePrediccion("http://x", CLAVE, http(lambda r: httpx.Response(404, json={"detail": "x"}))).consultar(1, 7) is None


def test_t03_t04_t05_usan_el_alcance_correcto_y_la_pyme_del_contexto():
    vistos = []

    def m(req):
        vistos.append(jwt.decode(req.headers["authorization"].split()[1], CLAVE.public_key(), algorithms=["EdDSA"], options={"verify_aud": False}))
        if req.url.path.endswith("/borradores/"):
            return httpx.Response(201, json={"id": "B-1"})
        return httpx.Response(200, json={"paros": [], "repuestos": []})

    n = ClienteNucleo("http://x", CLAVE, http(m))
    n.leer(1, 7, datetime.now(timezone.utc))
    n.buscar(1, "rodamiento")
    assert n.crear(1, 42, 5, 2) == "B-1"
    assert [(d["sub"], d["pyme"]) for d in vistos] == [("SA-02", 1)] * 3
    assert {d["scope"] for d in vistos} == {"paros:leer", "catalogo:leer", "borradores:crear"}


def test_los_nombres_se_piden_con_sa02_y_alcance_personas():
    vistos = []

    def m(req):
        vistos.append((req.url.path, jwt.decode(req.headers["authorization"].split()[1], CLAVE.public_key(), algorithms=["EdDSA"], options={"verify_aud": False})))
        return httpx.Response(200, json={"nombres": ["Ana López", "Marco Díaz"]})

    nombres = ClienteNucleo("http://x", CLAVE, http(m)).nombres(1)

    assert nombres == frozenset({"Ana López", "Marco Díaz"})
    ruta, token = vistos[0]
    assert ruta == "/api/interno/v1/personas/"
    assert (token["sub"], token["scope"], token["pyme"]) == ("SA-02", "personas:leer", 1)


def test_trazador_langsmith_envia_solo_lo_que_recibe():
    enviado = {}

    class Cliente:
        def create_run(self, **kw):
            enviado.update(kw)
    t = uuid.uuid4().hex
    TrazadorLangSmith(Cliente()).registrar({"traza_id": t, "pyme_id": 1, "maquina_id": 7, "alerta_id": 42, "estado": "completo", "pasos": 7})
    assert enviado["inputs"] == {"pyme_id": 1, "maquina_id": 7, "alerta_id": 42} and enviado["outputs"]["estado"] == "completo"
    assert str(enviado["id"]) == str(uuid.UUID(t))


def test_memoria_y_http_devuelven_los_mismos_nombres_y_enmascaran_igual():
    """DT-59: el adaptador en memoria no puede quedarse en el conjunto vacío.

    Con los mismos datos, los dos caminos dan el mismo conjunto y el mismo texto enmascarado;
    si memoria vuelve a devolver vacío, esta prueba falla.
    """
    from ms_agentes.adaptadores.salida.memoria import ProveedorDeNombresMemoria
    from ms_agentes.dominio.privacidad import enmascarar_texto

    sembrados = ["Ana López", "Marco Díaz"]

    def m(req):
        return httpx.Response(200, json={"nombres": sembrados})

    por_http = ClienteNucleo("http://x", CLAVE, http(m)).nombres(1)
    proveedor = ProveedorDeNombresMemoria()
    for nombre in sembrados:
        proveedor.sembrar(1, nombre)

    assert proveedor(1) == por_http == frozenset(sembrados)
    texto = "El técnico Ana López habló con Marco Díaz; no con Juana Ruiz."
    assert enmascarar_texto(texto, proveedor(1)) == enmascarar_texto(texto, por_http)
    assert "Juana Ruiz" in enmascarar_texto(texto, proveedor(1))  # solo se enmascara lo conocido
    assert proveedor(2) == frozenset()  # otra PYME no hereda nombres
