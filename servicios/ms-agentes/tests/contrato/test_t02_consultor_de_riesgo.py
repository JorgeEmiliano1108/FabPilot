"""Contrato de ConsultorDeRiesgo (T-02 → C-05, TL-2): el puntaje de UNA máquina de UNA PYME, o nada."""
from ms_agentes.dominio.modelos import Riesgo


def test_sin_puntaje_no_devuelve_nada(fabrica_servicios):
    assert fabrica_servicios.riesgo().consultar(1, 7) is None


def test_lo_sembrado_se_lee_igual(fabrica_servicios):
    assert fabrica_servicios.riesgo((1, 7, Riesgo(valor=0.82, umbral=0.70))).consultar(1, 7) == Riesgo(valor=0.82, umbral=0.70)


def test_aisla_por_pyme_y_maquina(fabrica_servicios):
    consultor = fabrica_servicios.riesgo((1, 7, Riesgo(valor=0.82, umbral=0.70)), (2, 9, Riesgo(valor=0.10, umbral=0.70)))
    assert consultor.consultar(2, 7) is None  # misma máquina, otra PYME (RF-02)
    assert consultor.consultar(1, 9) is None
