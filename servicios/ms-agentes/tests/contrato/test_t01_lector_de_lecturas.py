"""Contrato de LectorDeLecturas (T-01 → C-06, TL-2): aislamiento por PYME y máquina, ventana [desde, hasta) y orden (RF-02)."""
from datetime import timedelta

from tests.contrato.conftest import lectura

HORA = timedelta(hours=1)


def test_lo_sembrado_se_lee_igual(fabrica_servicios, ahora):
    sembrada = lectura(1, ahora, vibracion_mm_s=7.8, temperatura_c=61.5)
    assert fabrica_servicios.lecturas((1, 7, sembrada)).leer(1, 7, ahora - HORA, ahora + HORA) == [sembrada]


def test_sin_lecturas_devuelve_una_lista_vacia(fabrica_servicios, ahora):
    assert fabrica_servicios.lecturas().leer(1, 7, ahora - HORA, ahora + HORA) == []


def test_solo_devuelve_las_de_la_pyme_y_la_maquina_pedidas(fabrica_servicios, ahora):
    propia, ajena = lectura(1, ahora), lectura(2, ahora)
    lector = fabrica_servicios.lecturas((1, 7, propia), (2, 9, ajena))
    assert lector.leer(1, 7, ahora - HORA, ahora + HORA) == [propia]
    assert lector.leer(2, 7, ahora - HORA, ahora + HORA) == []  # PYME ajena con la máquina de otra
    assert lector.leer(1, 9, ahora - HORA, ahora + HORA) == []


def test_la_ventana_incluye_desde_y_excluye_hasta(fabrica_servicios, ahora):
    en_desde, en_hasta = lectura(1, ahora), lectura(2, ahora + HORA)
    assert fabrica_servicios.lecturas((1, 7, en_desde), (1, 7, en_hasta)).leer(1, 7, ahora, ahora + HORA) == [en_desde]


def test_ordena_de_la_mas_reciente_a_la_mas_antigua(fabrica_servicios, ahora):
    sembradas = [lectura(n, ahora + timedelta(minutes=m)) for n, m in ((1, 5), (2, 1), (3, 3))]
    esperadas = sorted(sembradas, key=lambda x: x.marca_de_tiempo, reverse=True)
    assert fabrica_servicios.lecturas(*[(1, 7, x) for x in sembradas]).leer(1, 7, ahora - HORA, ahora + HORA) == esperadas
