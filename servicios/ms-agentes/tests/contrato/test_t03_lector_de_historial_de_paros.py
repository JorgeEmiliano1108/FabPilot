"""Contrato de LectorDeHistorialParos (T-03 → C-03, TL-2). El endpoint de C-03 no existe (HU-06, DT-17).

[Supuesto] Las condiciones son una propuesta para ese endpoint: solo la PYME y máquina pedidas, y paros cuyo inicio
es posterior o igual a `desde`. No se exige un orden: el puerto no lo declara.
"""
from datetime import timedelta

from tests.contrato.conftest import paro


def ids(paros) -> list[str]:
    return sorted(p.id for p in paros)


def test_lo_sembrado_se_lee_igual(fabrica_nucleo, ahora):
    sembrado = paro(318, ahora)
    assert fabrica_nucleo.paros((1, 7, sembrado)).leer(1, 7, ahora - timedelta(days=1)) == [sembrado]


def test_sin_paros_devuelve_una_lista_vacia(fabrica_nucleo, ahora):
    assert fabrica_nucleo.paros().leer(1, 7, ahora - timedelta(days=1)) == []


def test_solo_devuelve_los_de_la_pyme_y_la_maquina_pedidas(fabrica_nucleo, ahora):
    lector = fabrica_nucleo.paros((1, 7, paro(1, ahora)), (2, 9, paro(2, ahora)))
    desde = ahora - timedelta(days=1)
    assert ids(lector.leer(1, 7, desde)) == ["P-1"]
    assert lector.leer(2, 7, desde) == [] and lector.leer(1, 9, desde) == []


def test_desde_incluye_los_iniciados_en_ese_instante_y_excluye_los_anteriores(fabrica_nucleo, ahora):
    lector = fabrica_nucleo.paros((1, 7, paro(1, ahora - timedelta(minutes=1))), (1, 7, paro(2, ahora)), (1, 7, paro(3, ahora + timedelta(minutes=1))))
    assert ids(lector.leer(1, 7, ahora)) == ["P-2", "P-3"]
