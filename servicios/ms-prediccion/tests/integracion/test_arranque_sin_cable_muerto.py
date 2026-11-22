"""C-4 / DT-80: el arranque no construye casos de uso que descarta (sin `_evaluar` muerto)."""
from pathlib import Path

from ms_prediccion.arranque import principal


def test_el_arranque_no_instancia_evaluar_maquina_sin_usarla():
    fuente = (Path(principal.__file__)).read_text()
    assert "EvaluarMaquina" not in fuente
    assert "_evaluar" not in fuente
    assert "construir_casos_de_uso" in fuente     # el caso de uso de consulta sigue cableado
