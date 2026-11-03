"""Contrato de AlmacenDeRiesgo (TL-2): lo guardado se obtiene igual, por (PYME, máquina), y el último prevalece.

Hoy solo hay un adaptador (en memoria, Matriz §6.4: C-05 no tiene base). Un adaptador persistente debe añadirse
a `ALMACENES` y pasar esta misma suite sin cambios.
"""
from datetime import timedelta

import pytest

from ms_prediccion.adaptadores.salida.modelo_y_almacen import AlmacenEnMemoria
from tests.contrato.conftest import puntaje

ALMACENES = [AlmacenEnMemoria]


@pytest.fixture(params=ALMACENES, ids=lambda c: c.__name__)
def almacen(request):
    return request.param()


def test_lo_guardado_se_obtiene_igual(almacen, ahora):
    guardado = puntaje(1, 7, 0.82, ahora)
    almacen.guardar(guardado)
    assert almacen.obtener(1, 7) == guardado


def test_sin_datos_no_devuelve_nada(almacen):
    assert almacen.obtener(1, 7) is None


def test_el_ultimo_guardado_prevalece(almacen, ahora):
    almacen.guardar(puntaje(1, 7, 0.10, ahora))
    ultimo = puntaje(1, 7, 0.90, ahora + timedelta(minutes=5))
    almacen.guardar(ultimo)
    assert almacen.obtener(1, 7) == ultimo


def test_aisla_por_pyme_y_maquina(almacen, ahora):
    propio = puntaje(1, 7, 0.82, ahora)
    almacen.guardar(propio)
    almacen.guardar(puntaje(2, 9, 0.55, ahora))
    assert almacen.obtener(1, 7) == propio
    assert almacen.obtener(2, 7) is None  # misma máquina, otra PYME (RF-02)
    assert almacen.obtener(1, 9) is None
