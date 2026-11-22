"""RF-06 (P-U04): puntaje y alerta sobre datos fijos. P-I02: las lecturas llegan solo por el puerto hacia C-06."""
from datetime import datetime, timezone

import pytest

from ms_prediccion.dominio.casos_de_uso import ConsultarRiesgo, EvaluarMaquina
from ms_prediccion.dominio.modelos import LecturaResumen, MaquinaAEvaluar
from ms_prediccion.adaptadores.salida.modelo_y_almacen import AlmacenEnMemoria, ModeloPlaceholder

AHORA = datetime(2026, 10, 25, 14, 0, tzinfo=timezone.utc)


class Lecturas:
    """Doble unitario: verifica el puerto ProveedorDeLecturas (contrato en tests/contrato/)."""
    def __init__(self):
        self.pedidas = []

    def recientes(self, pyme, maquina, desde, hasta):
        self.pedidas.append((pyme, maquina, desde, hasta))
        return [LecturaResumen(id="L-1", marca_de_tiempo=AHORA, valores={"vibracion_mm_s": 7.8})]


class Modelo:
    """Doble unitario: verifica el puerto ModeloDeRiesgo (contrato en tests/contrato/)."""
    def __init__(self, valor):
        self.valor = valor

    def puntuar(self, lecturas):
        return self.valor


class Alertas:
    """Doble unitario: verifica el puerto PublicadorDeAlertas (contrato en tests/contrato/)."""
    def __init__(self):
        self.creadas = []

    def crear(self, puntaje):
        self.creadas.append(puntaje)


def evaluar(valor, umbral=0.70):
    lec, alertas, almacen = Lecturas(), Alertas(), AlmacenEnMemoria()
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


def test_pide_lecturas_de_24_h_de_esa_pyme_y_maquina_y_guarda_el_puntaje():
    puntaje, lec, _, almacen = evaluar(0.5)
    assert lec.pedidas == [(1, 7, AHORA.replace(day=24), AHORA)]
    assert ConsultarRiesgo(almacen)(1, 7) == puntaje


def test_consultar_riesgo_no_cruza_pymes():
    _, _, _, almacen = evaluar(0.5)
    assert ConsultarRiesgo(almacen)(2, 7) is None


def test_el_modelo_placeholder_no_inventa_riesgo_sin_datos():
    assert ModeloPlaceholder().puntuar([]) == 0.0
