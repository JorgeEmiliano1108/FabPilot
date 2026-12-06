"""Cable C-05 → C-04 (ADR 0014): el diagnóstico se pide con SA-01 y falla cerrado.

El token y su privada nunca aparecen en un log: solo se registran ids, motivo y estado.
"""
import json
import logging
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx
import jwt
import pytest

from ms_prediccion.adaptadores.salida.clientes_http import ClienteAlertasNucleo, ClienteDiagnosticosC04
from ms_prediccion.dominio.modelos import PuntajeDeRiesgo
from tests.claves import PARES

CLAVE = PARES["SA-01"]


def cliente_http(manejador):
    return httpx.Client(base_url="http://c04", transport=httpx.MockTransport(manejador), follow_redirects=False)


def test_pide_el_diagnostico_con_sa01_y_devuelve_la_traza():
    vistas = []

    def manejador(req):
        vistas.append(req)
        return httpx.Response(200, json={"diagnostico": {"estado": "completo"}, "pasos": 1, "traza_id": "traza-abcd"})

    traza = ClienteDiagnosticosC04("http://c04", CLAVE, cliente_http(manejador)).solicitar(
        pyme_id=1, maquina_id=7, alerta_id=41)

    assert traza == "traza-abcd"
    [req] = vistas
    assert req.url.path == "/v1/diagnosticos"
    assert json.loads(req.content) == {"pyme_id": 1, "maquina_id": 7, "alerta_id": 41}
    token = req.headers["authorization"].split()[1]
    assert {k: jwt.get_unverified_header(token)[k] for k in ("alg", "kid")} == {"alg": "EdDSA", "kid": "SA-01"}
    assert jwt.decode(token, CLAVE.public_key(), algorithms=["EdDSA"], options={"verify_aud": False})["scope"].split() == ["diagnosticos:iniciar"]


def test_una_aceptacion_202_devuelve_la_traza_sin_esperar_al_grafo():
    def manejador(req):
        return httpx.Response(202, json={"traza_id": "aceptado-123", "alerta_id": 41, "estado": "en_proceso"})

    traza = ClienteDiagnosticosC04("http://c04", CLAVE, cliente_http(manejador)).solicitar(
        pyme_id=1, maquina_id=7, alerta_id=41)

    assert traza == "aceptado-123"


@pytest.mark.parametrize("estado,motivo", [(503, "respuesta_no_2xx"), (403, "respuesta_no_2xx")])
def test_una_respuesta_no_2xx_no_lanza_y_deja_traza_sin_token(caplog, estado, motivo):
    caplog.set_level(logging.WARNING, logger="seguridad")
    seen = []

    def manejador(req):
        seen.append(req)
        return httpx.Response(estado)

    resultado = ClienteDiagnosticosC04("http://c04", CLAVE, cliente_http(manejador)).solicitar(
        pyme_id=1, maquina_id=7, alerta_id=41)

    assert resultado is None and len(seen) == 1
    [evento] = [json.loads(r.getMessage()) for r in caplog.records if r.name == "seguridad"]
    assert evento["evento"] == "diagnostico_no_solicitado" and evento["motivo"] == motivo
    assert evento["estado"] == estado and evento["alerta_id"] == 41
    assert "Bearer" not in caplog.text and "eyJ" not in caplog.text


def test_sin_token_de_sa01_falla_cerrado_sin_llamar_a_c04(caplog, monkeypatch):
    caplog.set_level(logging.WARNING, logger="seguridad")
    monkeypatch.delenv("JWT_SA_01_PRIVADA", raising=False)
    monkeypatch.delenv("JWT_SA_01_PRIVADA_FILE", raising=False)

    def no_llamar(_req):
        raise AssertionError("sin privada no se puede firmar: no debe haber petición")

    resultado = ClienteDiagnosticosC04("http://c04", None, cliente_http(no_llamar)).solicitar(
        pyme_id=1, maquina_id=7, alerta_id=41)

    assert resultado is None
    [evento] = [json.loads(r.getMessage()) for r in caplog.records if r.name == "seguridad"]
    assert evento["motivo"] == "sin_token" and "Bearer" not in caplog.text


def test_un_error_de_red_falla_cerrado_y_deja_traza(caplog):
    caplog.set_level(logging.WARNING, logger="seguridad")

    def manejador(_req):
        raise httpx.ConnectError("no hay red")

    resultado = ClienteDiagnosticosC04("http://c04", CLAVE, cliente_http(manejador)).solicitar(
        pyme_id=1, maquina_id=7, alerta_id=41)

    assert resultado is None
    [evento] = [json.loads(r.getMessage()) for r in caplog.records if r.name == "seguridad"]
    assert evento["motivo"] == "error_de_red" and "no hay red" not in caplog.text


def test_sin_clave_sa03_la_alerta_no_se_crea_y_el_sembrador_puede_seguir(caplog, monkeypatch):
    """El sembrador corre sin secretos en desarrollador: fallar cerrado también aplica a crear la alerta."""
    caplog.set_level(logging.WARNING, logger="seguridad")
    monkeypatch.delenv("JWT_SA_03_PRIVADA", raising=False)
    monkeypatch.delenv("JWT_SA_03_PRIVADA_FILE", raising=False)

    def no_llamar(_req):
        raise AssertionError("sin privada no se puede firmar: no debe haber petición")

    puntaje = PuntajeDeRiesgo(pyme_id=1, maquina_id=7, valor=0.82, umbral=0.7, calculado_en=datetime.now(timezone.utc))
    assert ClienteAlertasNucleo("http://c03", None, cliente_http(no_llamar)).crear(puntaje) is None
    assert [json.loads(r.getMessage())["motivo"] for r in caplog.records if r.name == "seguridad"] == ["sin_token"]


def test_los_clientes_reales_hablan_con_un_servidor_de_prueba():
    """Servidor HTTP local: comprueba las dos rutas y los dos tokens sin red externa ni secretos en disco."""
    peticiones = []

    class Manejador(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def _responder(self, estado, cuerpo):
            datos = json.dumps(cuerpo).encode()
            self.send_response(estado)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)

        def do_POST(self):
            cuerpo = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            peticiones.append((self.path, self.headers["Authorization"], cuerpo))
            if self.path == "/api/interno/v1/alertas/":
                self._responder(201, {"id": 77})
            else:
                self._responder(200, {"traza_id": "traza-77", "pasos": 1})

    servidor = ThreadingHTTPServer(("127.0.0.1", 0), Manejador)
    hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
    hilo.start()
    try:
        base = f"http://127.0.0.1:{servidor.server_port}"
        puntaje = PuntajeDeRiesgo(pyme_id=1, maquina_id=7, valor=0.82, umbral=0.7, calculado_en=datetime.now(timezone.utc))
        alerta_id = ClienteAlertasNucleo(base, PARES["SA-03"]).crear(puntaje)
        traza = ClienteDiagnosticosC04(base, CLAVE).solicitar(pyme_id=1, maquina_id=7, alerta_id=alerta_id)
        assert (alerta_id, traza) == (77, "traza-77")
    finally:
        servidor.shutdown()
        servidor.server_close()
        hilo.join(timeout=2)

    [(ruta_alerta, autorizacion_alerta, cuerpo_alerta), (ruta_diag, autorizacion_diag, cuerpo_diag)] = peticiones
    assert ruta_alerta == "/api/interno/v1/alertas/" and ruta_diag == "/v1/diagnosticos"
    assert cuerpo_alerta == {"maquina_id": 7, "puntaje": 0.82, "umbral": 0.7}
    assert cuerpo_diag == {"pyme_id": 1, "maquina_id": 7, "alerta_id": 77}
    for autorizacion, cuenta, alcance in ((autorizacion_alerta, "SA-03", "alertas:crear"),
                                          (autorizacion_diag, "SA-01", "diagnosticos:iniciar")):
        token = autorizacion.split()[1]
        datos = jwt.decode(token, PARES[cuenta].public_key(), algorithms=["EdDSA"], options={"verify_aud": False})
        assert (datos["sub"], datos["pyme"]) == (cuenta, 1)
        assert datos["scope"].split() == [alcance]
