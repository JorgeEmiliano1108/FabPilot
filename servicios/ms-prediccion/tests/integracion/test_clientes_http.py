import jwt
import httpx
from datetime import datetime, timezone

from ms_prediccion.adaptadores.salida.clientes_http import ClienteAlertasNucleo, ClienteTelemetria
from ms_prediccion.dominio.modelos import PuntajeDeRiesgo

from tests.claves import PARES

CLAVE = PARES["SA-03"]
PUBLICA = CLAVE.public_key()


def verificado(req):
    """B9: el token lleva alg=EdDSA y kid=SA-03, y verifica con la pública de SA-03."""
    tk = req.headers["authorization"].split()[1]
    assert {k: jwt.get_unverified_header(tk)[k] for k in ("alg", "kid")} == {"alg": "EdDSA", "kid": "SA-03"}
    return jwt.decode(tk, PUBLICA, algorithms=["EdDSA"], options={"verify_aud": False})


def cliente_http(manejador):
    return httpx.Client(base_url="http://x", transport=httpx.MockTransport(manejador), follow_redirects=False)


def test_telemetria_pide_con_token_de_sa03_y_alcance_de_lectura():
    vistas = []

    def m(req):
        vistas.append(req)
        return httpx.Response(200, json=[{"id": "L-1", "marca_de_tiempo": "2026-10-25T14:00:00Z", "valores": {"a": 1.0}}])

    r = ClienteTelemetria("http://x", CLAVE, cliente_http(m)).recientes(1, 7, datetime(2026, 10, 24, tzinfo=timezone.utc), datetime(2026, 10, 25, tzinfo=timezone.utc))
    datos = verificado(vistas[0])
    assert [x.id for x in r] == ["L-1"] and (datos["sub"], datos["scope"], datos["pyme"]) == ("SA-03", "lecturas:leer", 1)
    assert vistas[0].url.path == "/v1/lecturas"
    assert vistas[0].url.params["limite"] == "5000"  # DT-27: el límite viaja en la petición, no depende del valor por omisión de C-06


def test_alerta_se_crea_en_el_endpoint_interno_con_alcance_de_alertas():
    vistas = []

    def m(req):
        vistas.append(req)
        return httpx.Response(201)

    ClienteAlertasNucleo("http://x", CLAVE, cliente_http(m)).crear(PuntajeDeRiesgo(pyme_id=1, maquina_id=7, valor=0.82, umbral=0.7, calculado_en=datetime.now(timezone.utc)))
    datos = verificado(vistas[0])
    assert vistas[0].url.path == "/api/interno/v1/alertas/" and datos["scope"] == "alertas:crear"
