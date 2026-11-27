"""Contrato mínimo de ModeloDeRiesgo (TL-2). El contrato completo del modelo real lo fija el ADR de C-05 (TL-6, TL-10).

Condiciones que ya exige el dominio: `EvaluarMaquina` recorta el puntaje a [0, 1], así que el modelo debe devolver un
número finito; y sin lecturas no hay alerta.
"""
import math

import pytest

from ms_prediccion.adaptadores.salida.modelo_estadistico import ModeloEstadistico
from ms_prediccion.adaptadores.salida.modelo_red import ModeloRedNeuronal
from tests.contrato.conftest import lectura

# Los dos adaptadores del puerto ModeloDeRiesgo: la red promovida y el baseline T4-bis.
MODELOS = [ModeloRedNeuronal, ModeloEstadistico]


@pytest.fixture(params=MODELOS, ids=lambda c: c.__name__)
def modelo(request):
    return request.param()


def test_devuelve_un_numero_finito(modelo, ahora):
    valor = modelo.puntuar([lectura(1, ahora, vibracion_mm_s=7.8), lectura(2, ahora, vibracion_mm_s=9.1)])
    assert isinstance(valor, float) and math.isfinite(valor)


def test_sin_lecturas_no_hay_riesgo(modelo):
    assert modelo.puntuar([]) == 0.0
