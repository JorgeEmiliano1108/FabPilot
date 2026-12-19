"""RF-06 (P-U04): puntaje y alerta sobre datos fijos. P-I02: las lecturas llegan solo por el puerto hacia C-06.

DT-28: los puertos son los adaptadores de memoria, que cumplen las suites de contrato; el modelo sigue siendo un doble porque fija el puntaje."""
from datetime import datetime, timedelta, timezone

import pytest

from ms_prediccion.dominio.casos_de_uso import ConsultarRiesgo, EvaluarMaquina
from ms_prediccion.dominio.modelos import LecturaResumen, MaquinaAEvaluar
from ms_prediccion.adaptadores.salida.memoria import ProveedorDeLecturasMemoria, PublicadorDeAlertasMemoria
from ms_prediccion.adaptadores.salida.modelo_estadistico import ModeloEstadistico
from ms_prediccion.adaptadores.salida.modelo_y_almacen import AlmacenEnMemoria

AHORA = datetime(2026, 10, 25, 14, 0, tzinfo=timezone.utc)


class Lecturas(ProveedorDeLecturasMemoria):
    """El adaptador de memoria con una lectura dentro de la ventana, que además anota las ventanas pedidas."""

    def __init__(self):
        super().__init__()
        self.pedidas = []
        self.sembrar(1, 7, LecturaResumen(id="L-1", marca_de_tiempo=AHORA - timedelta(minutes=1), valores={"vibracion_mm_s": 7.8}))

    def recientes(self, pyme, maquina, desde, hasta):
        self.pedidas.append((pyme, maquina, desde, hasta))
        return super().recientes(pyme, maquina, desde, hasta)


class Modelo:
    def __init__(self, valor):
        self.valor = valor

    def puntuar(self, lecturas):
        return self.valor


def evaluar(valor, umbral=0.70):
    lec, alertas, almacen = Lecturas(), PublicadorDeAlertasMemoria(), AlmacenEnMemoria()
    caso = EvaluarMaquina(lec, Modelo(valor), alertas, almacen, ahora=lambda: AHORA)
    return caso(MaquinaAEvaluar(pyme_id=1, maquina_id=7, umbral=umbral)), lec, alertas, almacen


def test_crea_alerta_cuando_el_puntaje_supera_el_umbral():
    puntaje, _, alertas, _ = evaluar(0.82)
    assert puntaje.supera_el_umbral and [(a.pyme_id, a.maquina_id, a.valor) for a in alertas.creadas] == [(1, 7, 0.82)]


@pytest.mark.parametrize("valor", [0.70, 0.69, 0.0])
def test_no_crea_alerta_si_no_supera_el_umbral(valor):
    """«Supera» es estrictamente mayor: un puntaje igual al umbral no alerta."""
    _, _, alertas, _ = evaluar(valor)
    assert alertas.creadas == []


@pytest.mark.parametrize("crudo,esperado", [(1.7, 1.0), (-3.0, 0.0)])
def test_el_puntaje_siempre_queda_entre_0_y_1(crudo, esperado):
    assert evaluar(crudo)[0].valor == esperado


def test_pide_ventana_de_6_h_igual_al_entrenamiento_y_guarda_el_puntaje():
    """El modelo se entrena con 24 lecturas a 15 min = 6 h (model card)."""
    puntaje, lec, _, almacen = evaluar(0.5)
    inicio = AHORA.replace(hour=8, minute=0)
    assert lec.pedidas == [(1, 7, inicio, AHORA)]
    assert ConsultarRiesgo(almacen)(1, 7) == puntaje


def test_consultar_riesgo_no_cruza_pymes():
    _, _, _, almacen = evaluar(0.5)
    assert ConsultarRiesgo(almacen)(2, 7) is None


def test_sin_lecturas_no_hay_puntaje_ni_alerta():
    alertas = PublicadorDeAlertasMemoria()
    almacen = AlmacenEnMemoria()
    evaluador = EvaluarMaquina(ProveedorDeLecturasMemoria(), Modelo(0.99), alertas, almacen, ahora=lambda: AHORA)
    puntaje = evaluador(MaquinaAEvaluar(pyme_id=1, maquina_id=7, umbral=0.70))

    assert puntaje is None  # Modo Básico: la ausencia se declara, no se puntúa como 0.0
    assert alertas.creadas == []
    assert ConsultarRiesgo(almacen)(1, 7) is None


def test_el_baseline_estadistico_no_inventa_riesgo_sin_datos():
    assert ModeloEstadistico().puntuar([]) == 0.0
