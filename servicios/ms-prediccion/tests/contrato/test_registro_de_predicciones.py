"""Contrato de RegistroDePredicciones (DT-24, ADR 0015 y 0055): cada evaluación deja una fila auditable.

Dos adaptadores: el de memoria y el de PostgreSQL. El de base se omite sin DB_HOST; para
ejecutarlo, usar `pruebas/ejecutar_servicio.sh ms-prediccion`.
"""
import os

import pytest
from sqlalchemy import create_engine, select

from ms_prediccion.adaptadores.salida.almacen_sql import RegistroPrediccionesSQL, metadata, prediccion
from ms_prediccion.adaptadores.salida.memoria import RegistroDePrediccionesMemoria
from ms_prediccion.arranque.base_de_datos import url_base_de_datos
from ms_prediccion.dominio.modelos import ResultadoDeRiesgo

HAY_BASE = bool(os.environ.get("DB_HOST"))


class _Registro:
    """Adaptador y lector de lo registrado, para que las pruebas no dependan de cómo se guarda."""

    def __init__(self, registro, leer):
        self.registro, self.leer = registro, leer


@pytest.fixture(params=["memoria", "postgres"])
def registro(request):
    if request.param == "memoria":
        memoria = RegistroDePrediccionesMemoria()
        yield _Registro(memoria, lambda: [(r.id, r.pyme_id, r.maquina_id, r.puntaje, r.nivel, r.alerta_creada_id)
                                          for r in memoria.registrados])
        return
    if not HAY_BASE:
        pytest.skip("requiere PostgreSQL (pruebas/ejecutar_servicio.sh ms-prediccion)")
    motor = create_engine(url_base_de_datos())
    metadata.create_all(motor)

    def leer():
        with motor.connect() as c:
            return [(f.id, f.pyme_id, f.maquina_id, f.puntaje, f.nivel, f.alerta_creada_id)
                    for f in c.execute(select(prediccion).order_by(prediccion.c.id))]
    try:
        yield _Registro(RegistroPrediccionesSQL(lambda: motor), leer)
    finally:
        metadata.drop_all(motor)
        motor.dispose()


def resultado(id_="R-1-7-20261205T120000Z", pyme=1, maquina=7, puntaje=0.9, nivel="alto", alerta=None):
    return ResultadoDeRiesgo(id=id_, pyme_id=pyme, maquina_id=maquina, puntaje=puntaje, umbral=0.7,
                             nivel=nivel, alerta_creada_id=alerta)


def test_toda_prediccion_deja_su_fila_con_o_sin_alerta(registro):
    registro.registro.registrar(resultado("R-1-7-A", puntaje=0.9, alerta=5))
    registro.registro.registrar(resultado("R-1-8-A", maquina=8, puntaje=0.2, nivel="bajo"))
    assert registro.leer() == [("R-1-7-A", 1, 7, 0.9, "alto", 5), ("R-1-8-A", 1, 8, 0.2, "bajo", None)]


def test_un_reenvio_de_la_misma_ventana_no_duplica_la_fila(registro):
    """WP-04: la clave es la ventana; la primera fila prevalece."""
    registro.registro.registrar(resultado(puntaje=0.9))
    registro.registro.registrar(resultado(puntaje=0.95))
    assert registro.leer() == [("R-1-7-20261205T120000Z", 1, 7, 0.9, "alto", None)]


def test_ventanas_distintas_son_filas_distintas(registro):
    registro.registro.registrar(resultado("R-1-7-20261205T120000Z"))
    registro.registro.registrar(resultado("R-1-7-20261205T180000Z"))
    assert len(registro.leer()) == 2


def test_dos_pymes_con_la_misma_maquina_no_se_mezclan(registro):
    registro.registro.registrar(resultado("R-1-7-A", pyme=1))
    registro.registro.registrar(resultado("R-2-7-A", pyme=2))
    assert {(f[0], f[1]) for f in registro.leer()} == {("R-1-7-A", 1), ("R-2-7-A", 2)}
