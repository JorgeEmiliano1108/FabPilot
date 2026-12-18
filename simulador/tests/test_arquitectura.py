"""DT-03: el generador es puro (sin red) y un import prohibido rompe el contrato de import-linter."""
import shutil
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def _lint(directorio: Path) -> subprocess.CompletedProcess:
    return subprocess.run([shutil.which("lint-imports") or "lint-imports", "--config", str(directorio / "pyproject.toml")],
                          cwd=directorio, capture_output=True, text=True,
                          env={"PYTHONPATH": str(directorio / "src"), "PATH": "/usr/local/bin:/usr/bin:/bin"})


def test_el_codigo_real_cumple_los_contratos():
    resultado = _lint(RAIZ)
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr
    assert "KEPT" in resultado.stdout


def test_un_import_de_red_en_el_generador_rompe_el_contrato(tmp_path):
    copia = tmp_path / "simulador"
    shutil.copytree(RAIZ, copia, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", ".venv"))
    with (copia / "src" / "simulador" / "generador.py").open("a", encoding="utf-8") as f:
        f.write("\nimport urllib.request\n")
    resultado = _lint(copia)
    assert resultado.returncode != 0 and "BROKEN" in resultado.stdout
