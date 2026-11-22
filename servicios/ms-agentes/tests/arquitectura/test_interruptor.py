"""DT-44 / LLM01: con el interruptor activo C-04 NO ejecuta el grafo, responde un estado claro y deja traza."""
import pytest

from ms_agentes.arranque import principal
from ms_agentes.dominio.errores import AgentesDesactivados


def test_el_interruptor_evita_ejecutar_el_grafo(monkeypatch):
    """Con AGENTES_DESACTIVADOS=1, construir_ejecutor devuelve un ejecutor que no llama al modelo."""
    monkeypatch.setenv("AGENTES_DESACTIVADOS", "1")
    monkeypatch.setenv("ADAPTADORES", "memoria")
    ejecutor = principal.construir_ejecutor()
    with pytest.raises(AgentesDesactivados):
        ejecutor.ejecutar(None, None, None, "traza")


def test_sin_interruptor_no_se_devuelve_el_ejecutor_desactivado(monkeypatch):
    from ms_agentes.dominio.interruptor import EjecutorDesactivado
    monkeypatch.delenv("AGENTES_DESACTIVADOS", raising=False)
    llamado = {"grafo": False}

    def falso(clave):
        llamado["grafo"] = True
        return type("A", (), {k: object() for k in ("modelo", "trazador", "lecturas", "riesgo", "paros", "repuestos", "borradores")})()

    monkeypatch.setattr(principal, "EjecutarDiagnostico", lambda *a: "grafo")
    monkeypatch.setattr(principal, "crear_adaptadores", falso)
    assert principal.construir_ejecutor() == "grafo"
    assert llamado["grafo"] and not isinstance(principal.construir_ejecutor(), EjecutorDesactivado)
