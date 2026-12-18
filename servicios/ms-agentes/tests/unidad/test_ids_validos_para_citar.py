"""DT-79 / LLM09: lo único que el modelo puede citar es lo que las herramientas devolvieron. Se prueba la pieza sin montar el grafo."""
from types import SimpleNamespace as N

from ms_agentes.adaptadores.salida.grafo_langgraph import ids_validos_para_citar


def test_incluye_lecturas_paros_componentes_ficha_y_fragmentos():
    estado = {
        "lecturas": [N(id="L-1"), N(id="L-2")],
        "ficha": N(id=9, componentes=[N(id=3), N(id=4)]),
        "fragmentos": [N(documento_id=11, pagina=14)],
    }
    assert ids_validos_para_citar(estado, [N(id="P-7")]) == {"L-1", "L-2", "P-7", "C-3", "C-4", "F-9", "M-11#p14"}


def test_sin_ficha_ni_fragmentos_solo_lecturas_y_paros():
    assert ids_validos_para_citar({"lecturas": [N(id="L-1")]}, [N(id="P-1")]) == {"L-1", "P-1"}


def test_una_ficha_sin_id_no_aporta_su_propio_id():
    estado = {"lecturas": [], "ficha": N(id=None, componentes=[N(id=3)])}
    assert ids_validos_para_citar(estado, []) == {"C-3"}
