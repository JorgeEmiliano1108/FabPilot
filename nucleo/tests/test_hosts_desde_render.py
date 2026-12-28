"""Render da a cada servicio su propio subdominio y lo publica en RENDER_EXTERNAL_HOSTNAME.

Con la lista fija del blueprint, recrear el servicio dejó la comprobación de salud en 400 (DisallowedHost):
el host nuevo no estaba permitido y Render no publicaba la demo (2026-12-28).
"""
import json
import os
import subprocess
import sys
from pathlib import Path


def hosts_permitidos(extra):
    entorno = os.environ.copy()
    entorno["DJANGO_SECRET_KEY"] = "clave-de-prueba"
    entorno["DATABASE_URL"] = "postgresql://svc_django:x@localhost:5432/nucleo"
    entorno.pop("RENDER_EXTERNAL_HOSTNAME", None)
    entorno.pop("DJANGO_ALLOWED_HOSTS", None)
    entorno.update(extra)
    resultado = subprocess.run(
        [sys.executable, "-c", "import json, config.settings as s; print(json.dumps(s.ALLOWED_HOSTS))"],
        cwd=Path(__file__).resolve().parents[1],
        env=entorno,
        capture_output=True,
        text=True,
    )
    assert resultado.returncode == 0, resultado.stderr
    return json.loads(resultado.stdout)


def test_el_host_que_asigna_render_se_permite():
    hosts = hosts_permitidos({"RENDER_EXTERNAL_HOSTNAME": "fabpilot-demo-irs4.onrender.com",
                              "DJANGO_ALLOWED_HOSTS": "localhost,127.0.0.1"})
    assert "fabpilot-demo-irs4.onrender.com" in hosts
    assert "localhost" in hosts


def test_sin_render_la_lista_no_cambia():
    assert hosts_permitidos({"DJANGO_ALLOWED_HOSTS": "localhost,127.0.0.1"}) == ["localhost", "127.0.0.1"]
