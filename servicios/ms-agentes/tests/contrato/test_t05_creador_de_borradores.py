"""Contrato de CreadorDeBorradores (T-05 → C-03, TL-2). El endpoint de C-03 no existe (HU-07, DT-17).

LLM06: el puerto solo CREA borradores y todo borrador nace en estado «borrador»: no hay forma de crear uno aprobado o enviado.
"""


def test_crear_deja_el_borrador_con_los_datos_recibidos_en_estado_borrador(fabrica_nucleo):
    creador = fabrica_nucleo.borradores()
    borrador_id = creador.crear(1, 42, 5, 2)
    assert borrador_id and fabrica_nucleo.borradores_creados() == [(borrador_id, 1, 42, 5, 2, "borrador")]


def test_cada_llamada_crea_un_borrador_con_su_propio_id(fabrica_nucleo):
    creador = fabrica_nucleo.borradores()
    a, b = creador.crear(1, 42, 5, 1), creador.crear(2, 43, 6, 3)
    assert a != b and [x[5] for x in fabrica_nucleo.borradores_creados()] == ["borrador", "borrador"]
