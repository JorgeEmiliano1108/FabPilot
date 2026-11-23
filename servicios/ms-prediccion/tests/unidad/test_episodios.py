"""DT-23 / ADR 0014: UNA alerta por episodio, no una por ciclo de 15 min.

Un episodio se abre cuando el puntaje cruza el umbral hacia arriba y se cierra cuando vuelve a bajar.
Los ciclos siguientes por encima del umbral NO generan alerta nueva.
"""
from datetime import datetime, timezone

import pytest

from ms_prediccion.adaptadores.salida.modelo_y_almacen import AlmacenEnMemoria
from ms_prediccion.dominio.casos_de_uso import EvaluarMaquina
from ms_prediccion.dominio.episodios import inicia_episodio
from ms_prediccion.dominio.modelos import LecturaResumen, MaquinaAEvaluar, PuntajeDeRiesgo

AHORA = datetime(2026, 10, 25, 14, 0, tzinfo=timezone.utc)


class Lecturas:
    """Doble unitario: verifica el puerto ProveedorDeLecturas (contrato en tests/contrato/)."""

    def recientes(self, pyme, maquina, desde, hasta):
        return [LecturaResumen(id="L-1", marca_de_tiempo=AHORA, valores={"v": 1.0})]


class Modelo:
    """Doble unitario: verifica el puerto ModeloDeRiesgo (contrato en tests/contrato/)."""

    def __init__(self, valor):
        self.valor = valor

    def puntuar(self, lecturas):
        return self.valor


class ModeloEnSecuencia:
    """Doble unitario: verifica el puerto ModeloDeRiesgo con valores distintos por evaluación."""

    def __init__(self, valores):
        self.valores = iter(valores)

    def puntuar(self, lecturas):
        return next(self.valores)


class Alertas:
    """Doble unitario: verifica el puerto PublicadorDeAlertas (contrato en tests/contrato/)."""

    def __init__(self):
        self.creadas = []

    def crear(self, puntaje):
        self.creadas.append(puntaje)


def puntaje(valor, umbral=0.70):
    return PuntajeDeRiesgo(pyme_id=1, maquina_id=7, valor=valor, umbral=umbral, calculado_en=AHORA)


@pytest.mark.parametrize("anterior,actual,esperado", [
    (None, 0.82, True),          # primero sobre el umbral: abre episodio
    (0.82, 0.85, False),         # sigue el episodio: no alerta nueva
    (0.82, 0.50, False),         # baja: cierra el episodio, sin alerta
    (0.50, 0.82, True),          # vuelve a subir: episodio nuevo
    (0.70, 0.82, True),          # el umbral es estricto: 0.70 ya estaba cerrado
    (0.82, 0.70, False),         # igual al umbral no alerta
])
def test_la_regla_de_episodio(anterior, actual, esperado):
    anterior = None if anterior is None else puntaje(anterior)
    assert inicia_episodio(anterior, puntaje(actual)) is esperado


def evaluar_en_secuencia(valores, maquina=7, pyme=1):
    lec, alertas, almacen = Lecturas(), Alertas(), AlmacenEnMemoria()
    caso = EvaluarMaquina(lec, ModeloEnSecuencia(valores), alertas, almacen, ahora=lambda: AHORA)
    for _ in valores:
        caso(MaquinaAEvaluar(pyme_id=pyme, maquina_id=maquina, umbral=0.70))
    return alertas


def test_varios_ciclos_sobre_el_umbral_crean_una_sola_alerta():
    assert len(evaluar_en_secuencia([0.82, 0.85, 0.91]).creadas) == 1


def test_bajar_y_volver_a_subir_crea_un_episodio_nuevo():
    assert len(evaluar_en_secuencia([0.82, 0.85, 0.50, 0.82]).creadas) == 2


def test_los_episodios_son_independientes_por_maquina_y_pyme():
    lec, alertas, almacen = Lecturas(), Alertas(), AlmacenEnMemoria()
    caso = EvaluarMaquina(lec, Modelo(0.82), alertas, almacen, ahora=lambda: AHORA)
    for pyme, maquina in [(1, 7), (1, 7), (1, 8), (2, 7)]:
        caso(MaquinaAEvaluar(pyme_id=pyme, maquina_id=maquina, umbral=0.70))
    assert [(a.pyme_id, a.maquina_id) for a in alertas.creadas] == [(1, 7), (1, 8), (2, 7)]
