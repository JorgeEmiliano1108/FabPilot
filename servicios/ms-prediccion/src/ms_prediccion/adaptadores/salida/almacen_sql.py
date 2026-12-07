"""Adaptador de salida del riesgo hacia su propia base PostgreSQL (ADR 0055).

El dominio y los puertos no conocen SQLAlchemy: solo `guardar` y `obtener`. El motor se crea
de forma perezosa para que arrancar el servicio no exija conectar y las pruebas sin base
sigan funcionando con el adaptador en memoria.
"""
from collections.abc import Callable

from sqlalchemy import Boolean, Column, Float, Integer, MetaData, String, Table, TIMESTAMP, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.engine import Engine

from ...dominio.modelos import PuntajeDeRiesgo, ResultadoDeRiesgo

metadata = MetaData()

riesgo = Table(
    "riesgo", metadata,
    Column("pyme_id", Integer, primary_key=True),
    Column("maquina_id", Integer, primary_key=True),
    Column("valor", Float, nullable=False),
    Column("umbral", Float, nullable=False),
    Column("calculado_en", TIMESTAMP(timezone=True), nullable=False),
    Column("sin_evidencia", Boolean, nullable=False),
    Column("alerta_creada_id", Integer, nullable=True),
)

prediccion = Table(
    "prediccion", metadata,
    Column("id", String(64), primary_key=True),  # R-<pyme>-<maquina>-<ventana>: idempotente por ventana
    Column("pyme_id", Integer, nullable=False),
    Column("maquina_id", Integer, nullable=False),
    Column("puntaje", Float, nullable=False),
    Column("umbral", Float, nullable=False),
    Column("nivel", String(8), nullable=False),
    Column("sin_evidencia", Boolean, nullable=False),
    Column("alerta_creada_id", Integer, nullable=True),
    Column("diagnostico_id", String(64), nullable=True),
    Column("registrado_en", TIMESTAMP(timezone=True), nullable=False, server_default=func.now()),
)

class AlmacenPostgres:
    """Último puntaje por (PYME, máquina). Hasta que C-05 tenga migraciones propias, la tabla
    se crea de forma idempotente en el primer uso; no hay escrituras fuera de este adaptador."""

    def __init__(self, fabrica_de_motor: Callable[[], Engine] | None = None):
        if fabrica_de_motor is None:
            raise RuntimeError("AlmacenPostgres necesita una fábrica de motor (arranque/base_de_datos.py).")
        self._fabrica = fabrica_de_motor
        self._motor: Engine | None = None

    @property
    def motor(self) -> Engine:
        if self._motor is None:
            self._motor = self._fabrica()
            metadata.create_all(self._motor)
        return self._motor

    def crear_tabla(self) -> None:
        metadata.create_all(self.motor)

    def guardar(self, puntaje: PuntajeDeRiesgo) -> None:
        valores = {
            "pyme_id": puntaje.pyme_id, "maquina_id": puntaje.maquina_id,
            "valor": puntaje.valor, "umbral": puntaje.umbral,
            "calculado_en": puntaje.calculado_en, "sin_evidencia": puntaje.sin_evidencia,
            "alerta_creada_id": puntaje.alerta_creada_id,
        }
        with self.motor.begin() as c:
            c.execute(pg_insert(riesgo).values(**valores).on_conflict_do_update(
                index_elements=["pyme_id", "maquina_id"], set_=valores))

    def obtener(self, pyme_id: int, maquina_id: int) -> PuntajeDeRiesgo | None:
        with self.motor.connect() as c:
            fila = c.execute(select(riesgo).where(
                riesgo.c.pyme_id == pyme_id, riesgo.c.maquina_id == maquina_id)).first()
        if fila is None:
            return None
        return PuntajeDeRiesgo(
            pyme_id=fila.pyme_id, maquina_id=fila.maquina_id, valor=fila.valor, umbral=fila.umbral,
            calculado_en=fila.calculado_en, sin_evidencia=fila.sin_evidencia,
            alerta_creada_id=fila.alerta_creada_id,
        )


class RegistroPrediccionesSQL:
    """Registro auditable del lote (ADR 0055). La clave `id` hace idempotente un reenvío de la ventana."""

    def __init__(self, fabrica_de_motor):
        if fabrica_de_motor is None:
            raise RuntimeError("RegistroPrediccionesSQL necesita una fábrica de motor.")
        self._fabrica = fabrica_de_motor
        self._motor = None

    @property
    def motor(self):
        if self._motor is None:
            self._motor = self._fabrica()
            metadata.create_all(self._motor)
        return self._motor

    def registrar(self, resultado: ResultadoDeRiesgo) -> None:
        with self.motor.begin() as c:
            c.execute(pg_insert(prediccion).values(
                id=resultado.id, pyme_id=resultado.pyme_id, maquina_id=resultado.maquina_id,
                puntaje=resultado.puntaje, umbral=resultado.umbral, nivel=resultado.nivel,
                sin_evidencia=resultado.sin_evidencia, alerta_creada_id=resultado.alerta_creada_id,
                diagnostico_id=resultado.diagnostico_id,
            ).on_conflict_do_nothing(index_elements=["id"]))
