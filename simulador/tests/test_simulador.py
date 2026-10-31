import json
import threading
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer

from simulador.__main__ import main
from simulador.generador import generar, leer_csv

INICIO = datetime(2026, 10, 25, 8, 0, tzinfo=timezone.utc)


def test_misma_semilla_mismos_datos():
    a, b = list(generar(42, 10, INICIO)), list(generar(42, 10, INICIO))
    assert a == b and a != list(generar(43, 10, INICIO))


def test_la_degradacion_sube_vibracion_y_temperatura_hasta_la_falla():
    d = list(generar(42, 20, INICIO, degradar_desde=10))
    sanas, finales = d[:10], d[-3:]
    assert max(x["valores"]["vibracion_mm_s"] for x in sanas) < 4 < min(x["valores"]["vibracion_mm_s"] for x in finales)
    assert d[-1]["valores"]["temperatura_c"] > 65


def test_el_formato_cumple_el_esquema_de_c06():
    import re
    for x in generar(1, 5, INICIO):
        assert datetime.fromisoformat(x["marca_de_tiempo"]).tzinfo is not None
        assert 1 <= len(x["valores"]) <= 32 and all(re.fullmatch(r"[a-z][a-z0-9_]{0,39}", k) for k in x["valores"])


def test_carga_csv(tmp_path):
    f = tmp_path / "l.csv"
    f.write_text("marca_de_tiempo,vibracion_mm_s,temperatura_c\n2026-10-25T08:00:00+00:00,2.5,45\n")
    assert list(leer_csv(str(f))) == [{"marca_de_tiempo": "2026-10-25T08:00:00+00:00", "valores": {"vibracion_mm_s": 2.5, "temperatura_c": 45.0}}]


def test_solo_llega_a_ingesta_con_el_token_y_sin_imprimirlo(tmp_path, capsys):
    vistas = []

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            vistas.append((self.path, self.headers["Authorization"], json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
            self.send_response(201); self.end_headers(); self.wfile.write(b'{"id":"L-1"}')

        def log_message(self, *a):
            pass
    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    tok = tmp_path / "t"
    tok.write_text("TOKEN-SECRETO\n")
    code = main(["--url", f"http://127.0.0.1:{srv.server_port}", "--dispositivo", "sim-01", "--token-archivo", str(tok), "--muestras", "3"])
    srv.shutdown()
    assert code == 0 and len(vistas) == 3
    assert {v[0] for v in vistas} == {"/ingesta/lecturas"} and {v[1] for v in vistas} == {"Bearer TOKEN-SECRETO"}
    assert vistas[0][2]["dispositivo_id"] == "sim-01"
    assert "TOKEN-SECRETO" not in capsys.readouterr().out
