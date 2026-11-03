"""Contrato de Trazador (E-02, TL-2): la traza llega YA enmascarada; el adaptador registra lo recibido, ni más ni menos (RNF-06)."""
from tests.contrato.conftest import traza


def test_lo_registrado_es_lo_recibido_sin_agregar_ni_quitar_campos(fabrica_trazador):
    recibida = traza()
    fabrica_trazador.trazador().registrar(recibida)
    assert fabrica_trazador.trazas_registradas() == [recibida]


def test_cada_llamada_deja_su_propio_registro_en_orden(fabrica_trazador):
    trazador = fabrica_trazador.trazador()
    primera, segunda = traza(), traza(estado="incompleto", pasos=3)
    trazador.registrar(primera)
    trazador.registrar(segunda)
    assert fabrica_trazador.trazas_registradas() == [primera, segunda]
