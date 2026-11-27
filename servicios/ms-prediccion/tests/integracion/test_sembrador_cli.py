"""El sembrador de demo corre como CLI: ids visibles, secretos invisibles y una sola alerta por ventana."""
import json
import os
import subprocess
import sys
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from cryptography.hazmat.primitives import serialization

from tests.claves import PARES


def pem_privada(clave):
    return clave.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                               serialization.NoEncryption()).decode()


def servidor_de_prueba(peticiones):
    class Manejador(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            cuerpo = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            peticiones.append((self.path, self.headers["Authorization"], cuerpo))
            id_alerta = sum(1 for ruta, _, _ in peticiones if ruta.endswith("/alertas/"))
            respuesta = {"id": id_alerta} if self.path.endswith("/alertas/") else {"traza_id": f"traza-{id_alerta}", "pasos": 1}
            datos = json.dumps(respuesta).encode()
            self.send_response(201 if self.path.endswith("/alertas/") else 200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)

    servidor = ThreadingHTTPServer(("127.0.0.1", 0), Manejador)
    hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
    hilo.start()
    return servidor, hilo


def entorno(tmp_path, base, privadas):
    env = os.environ.copy()
    env.update({
        "PYTHONPATH": str(Path(__file__).resolve().parents[2] / "src"),
        "URL_NUCLEO": base, "URL_AGENTES": base,
        "JWT_SA_01_PRIVADA_FILE": str(privadas[0]), "JWT_SA_03_PRIVADA_FILE": str(privadas[1]),
        "SEMBRADOR_ESTADO": str(tmp_path / "estado.json"),
        "PYME_ID": "1", "MAQUINA_ID": "7", "DISPOSITIVO": "sim-01", "SEMILLA": "42", "UMBRAL": "0.7",
    })
    return env


def test_la_cli_imprime_ids_sin_tokens_y_es_idempotente(tmp_path):
    peticiones = []
    servidor, hilo = servidor_de_prueba(peticiones)
    privadas = (tmp_path / "sa01.pem", tmp_path / "sa03.pem")
    privadas[0].write_text(pem_privada(PARES["SA-01"]))
    privadas[1].write_text(pem_privada(PARES["SA-03"]))
    env = entorno(tmp_path, f"http://127.0.0.1:{servidor.server_port}", privadas)
    try:
        primera = subprocess.run([sys.executable, "-m", "ms_prediccion.sembrador"], env=env,
                                 capture_output=True, text=True, timeout=60)
        segunda = subprocess.run([sys.executable, "-m", "ms_prediccion.sembrador"], env=env,
                                 capture_output=True, text=True, timeout=60)
    finally:
        servidor.shutdown()
        servidor.server_close()
        hilo.join(timeout=2)

    salida = primera.stdout + primera.stderr + segunda.stdout + segunda.stderr
    assert primera.returncode == segunda.returncode == 0, salida
    for clave in ("lectura_id=", "riesgo_id=", "alerta_id=", "diagnostico_id=", "dispositivo=sim-01"):
        assert clave in primera.stdout
    assert "alerta_id=1" in primera.stdout and "diagnostico_id=traza-1" in primera.stdout
    assert "L-42-000" in primera.stdout
    assert [ruta for ruta, _, _ in peticiones].count("/api/interno/v1/alertas/") == 1
    assert [ruta for ruta, _, _ in peticiones].count("/v1/diagnosticos") == 1
    assert json.loads(tmp_path.joinpath("estado.json").read_text())
    assert "Bearer" not in salida and "eyJ" not in salida
    assert pem_privada(PARES["SA-01"]) not in salida and pem_privada(PARES["SA-03"]) not in salida


def test_la_cli_falla_cerrado_sin_secretos(tmp_path):
    """Sin privadas SA-01/SA-03 la siembra no puede producir Alerta ni Diagnóstico: sale != 0."""
    env = os.environ.copy()
    env.update({
        "PYTHONPATH": str(Path(__file__).resolve().parents[2] / "src"),
        "URL_NUCLEO": "http://127.0.0.1:1", "URL_AGENTES": "http://127.0.0.1:1",
        "SEMBRADOR_ESTADO": str(tmp_path / "estado.json"),
        "SEMBRADOR_PERMISIVO": "0",
    })
    for clave in ("JWT_SA_01_PRIVADA", "JWT_SA_03_PRIVADA", "JWT_SA_01_PRIVADA_FILE", "JWT_SA_03_PRIVADA_FILE"):
        env.pop(clave, None)

    resultado = subprocess.run([sys.executable, "-m", "ms_prediccion.sembrador"], env=env,
                               capture_output=True, text=True, timeout=60)
    salida = resultado.stdout + resultado.stderr
    assert resultado.returncode != 0, salida
    assert "FALLO" in salida
    assert "Bearer" not in salida and "eyJ" not in salida
