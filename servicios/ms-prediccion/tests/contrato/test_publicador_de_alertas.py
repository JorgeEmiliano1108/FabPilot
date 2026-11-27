"""Contrato de PublicadorDeAlertas (TL-2): crear deja la alerta con su PYME, máquina, puntaje y umbral (RF-06),
y devuelve el id que el lote necesita para pedir el diagnóstico a C-04.
"""
from tests.contrato.conftest import puntaje


def test_crear_deja_la_alerta_con_pyme_maquina_puntaje_y_umbral(fabrica, ahora):
    fabrica.alertas().crear(puntaje(1, 7, 0.82, ahora, umbral=0.7))
    assert fabrica.alertas_creadas() == [(1, 7, 0.82, 0.7)]


def test_cada_llamada_deja_su_propia_alerta_en_orden(fabrica, ahora):
    publicador = fabrica.alertas()
    publicador.crear(puntaje(1, 7, 0.82, ahora))
    publicador.crear(puntaje(2, 9, 0.91, ahora))
    assert fabrica.alertas_creadas() == [(1, 7, 0.82, 0.7), (2, 9, 0.91, 0.7)]


def test_crear_devuelve_un_id_distinto_por_alerta(fabrica, ahora):
    publicador = fabrica.alertas()
    primero = publicador.crear(puntaje(1, 7, 0.82, ahora))
    segundo = publicador.crear(puntaje(1, 8, 0.91, ahora))
    assert isinstance(primero, int) and isinstance(segundo, int) and primero != segundo
