"""C-10 · El fragmentador respeta los marcadores de página producidos por C-11."""
from ms_conocimiento.adaptadores.salida import repositorio


def test_marcadores_de_pagina_guian_los_fragmentos():
    markdown = """<!-- pagina: 1 -->
Cambiar aceite cada 500 horas.

<!-- pagina: 14 -->
Revisar el filtro cada 6 meses.
"""
    fragmentos = repositorio.fragmentar(markdown)
    assert [pagina for pagina, _ in fragmentos] == [1, 14]
    assert "Cambiar aceite" in fragmentos[0][1]
    assert "filtro" in fragmentos[1][1]


def test_encabezado_antiguo_con_p_tambien_fija_la_pagina():
    fragmentos = repositorio.fragmentar("# Manual p.7\n\nCambiar aceite cada 500 horas.\n")
    assert [pagina for pagina, _ in fragmentos] == [7]
