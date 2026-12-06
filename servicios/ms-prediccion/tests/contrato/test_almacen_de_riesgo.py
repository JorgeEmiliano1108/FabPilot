"""Contrato de AlmacenDeRiesgo (TL-2): lo guardado se obtiene igual, por (PYME, máquina), y el último prevalece.

Dos adaptadores (ADR 0055): el de memoria, para desarrollo y pruebas, y el de PostgreSQL, que
sobrevive a la recreación del adaptador. El de base se omite sin DB_HOST; para ejecutarlo,
usar `pruebas/ejecutar_servicio.sh ms-prediccion`.
"""
import os
from datetime import timedelta

import pytest
from sqlalchemy import create_engine

from ms_prediccion.adaptadores.salida.almacen_sql import AlmacenPostgres, metadata
from ms_prediccion.adaptadores.salida.modelo_y_almacen import AlmacenEnMemoria
from ms_prediccion.arranque.base_de_datos import url_base_de_datos
from tests.contrato.conftest import puntaje

HAY_BASE = bool(os.environ.get("DB_HOST"))


@pytest.fixture(params=["memoria", "postgres"])
def almacen(request):
    if request.param == "memoria":
        yield AlmacenEnMemoria()
        return
    if not HAY_BASE:
        pytest.skip("requiere PostgreSQL (pruebas/ejecutar_servicio.sh ms-prediccion)")
    motor = create_engine(url_base_de_datos())
    metadata.create_all(motor)
    try:
        yield AlmacenPostgres(lambda: motor)
    finally:
        metadata.drop_all(motor)
        motor.dispose()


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


def test_sobrevive_a_la_recreacion_del_adaptador(ahora):
    """WP-03: la brecha DT-19 era que el puntaje se perdía al reiniciar C-05."""
    if not HAY_BASE:
        pytest.skip("requiere PostgreSQL (pruebas/ejecutar_servicio.sh ms-prediccion)")
    motor = create_engine(url_base_de_datos())
    metadata.create_all(motor)
    try:
        guardado = puntaje(1, 7, 0.82, ahora)
        AlmacenPostgres(lambda: motor).guardar(guardado)
        otro = AlmacenPostgres(lambda: motor)
        assert otro.obtener(1, 7) == guardado
    finally:
        metadata.drop_all(motor)
        motor.dispose()
