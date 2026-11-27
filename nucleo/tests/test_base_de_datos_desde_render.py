"""La URL interna que Render inyecta debe bastar para configurar C-07 (ADR 0040).

El blueprint no puede publicar `host` de Postgres, pero sí `connectionString`: derivar de ahí evita
que un `DB_HOST` copiado a mano deje el servicio en bucle de reinicio.
"""
import json
import os
import subprocess
import sys
from pathlib import Path


def configuracion(entorno):
    resultado = subprocess.run(
        [sys.executable, "-c", "import json, config.settings as s; print(json.dumps(s.DATABASES['default']))"],
        cwd=Path(__file__).resolve().parents[1],
        env=entorno,
        capture_output=True,
        text=True,
    )
    assert resultado.returncode == 0, resultado.stderr
    return json.loads(resultado.stdout)


def test_la_url_interna_de_render_configura_la_base():
    entorno = os.environ.copy()
    entorno["DJANGO_SECRET_KEY"] = "clave-de-prueba"
    entorno["DATABASE_URL"] = "postgresql://svc_django:clave%40segura@dpg-abc123-a:5432/nucleo"
    for clave in ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD"):
        entorno.pop(clave, None)

    bd = configuracion(entorno)
    assert bd["HOST"] == "dpg-abc123-a"
    assert bd["PORT"] == "5432"
    assert bd["NAME"] == "nucleo"
    assert bd["USER"] == "svc_django"
    assert bd["PASSWORD"] == "clave@segura"


def test_sin_url_se_mantienen_las_variables_de_podman():
    entorno = os.environ.copy()
    entorno["DJANGO_SECRET_KEY"] = "clave-de-prueba"
    entorno.pop("DATABASE_URL", None)
    entorno.update(DB_HOST="postgres-nucleo", DB_PORT="5432", DB_NAME="nucleo",
                   DB_USER="svc_django", DB_PASSWORD="secreto-local")

    bd = configuracion(entorno)
    assert bd["HOST"] == "postgres-nucleo"
    assert bd["PASSWORD"] == "secreto-local"


def test_la_url_de_render_gana_a_un_db_host_manual_equivocado():
    entorno = os.environ.copy()
    entorno["DJANGO_SECRET_KEY"] = "clave-de-prueba"
    entorno["DATABASE_URL"] = "postgresql://svc_django:clave@dpg-correcto-a:5432/nucleo"
    entorno["DB_HOST"] = "e30830ea28d9352ff91f9f39ff133fe9"

    assert configuracion(entorno)["HOST"] == "dpg-correcto-a"
