"""Suites de contrato de los puertos de salida de C-06 (TL-2, SICP §2.1.3).

Un puerto no se define solo por su firma sino por las condiciones que sus operaciones cumplen. Cada
suite de este paquete se ejecuta contra TODOS los adaptadores de la fixture `fabrica`: el de memoria
y el real (PostgreSQL, que se omite sin DB_HOST; usar pruebas/ejecutar_servicio.sh ms-telemetria).

Patrón para otros servicios: una fábrica por adaptador que sabe sembrar sus datos y observar lo que
el puerto no deja leer; las pruebas solo hablan con el puerto y con la fábrica.
"""
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, insert, text

from ms_telemetria.adaptadores.salida import memoria
from ms_telemetria.adaptadores.salida.repositorios import RegistroDeRechazosSQL, RepositorioDispositivosSQL, RepositorioLecturasSQL
from ms_telemetria.adaptadores.salida.tablas import dispositivo as tabla_dispositivo
from ms_telemetria.dominio.casos_de_uso import hash_de_token
from ms_telemetria.dominio.modelos import Dispositivo, LecturaEntrante

HAY_BASE = bool(os.environ.get("DB_HOST"))
RAIZ = Path(__file__).resolve().parents[2]


class FabricaMemoria:
    nombre = "memoria"

    def dispositivos(self, *registrados: tuple[str, Dispositivo, bool]):
        repo = memoria.RepositorioDispositivosMemoria()
        for token, disp, activo in registrados:
            repo.registrar(hash_de_token(token), disp, activo=activo)
        return repo

    def lecturas(self, *dispositivos: Dispositivo):
        return memoria.RepositorioLecturasMemoria()

    def rechazos(self):
        self._rechazos = memoria.RegistroDeRechazosMemoria()
        return self._rechazos

    def rechazos_registrados(self) -> list[tuple[str | None, str, int]]:
        return list(self._rechazos.registros)


class FabricaPostgres:
    nombre = "postgres"

    def __init__(self, motor):
        self._motor = motor
        with motor.begin() as c:
            c.execute(text("truncate rechazo, lectura, dispositivo restart identity"))

    def _sembrar(self, token: str, disp: Dispositivo, activo: bool = True) -> None:
        with self._motor.begin() as c:
            c.execute(insert(tabla_dispositivo).values(id=disp.id, pyme_id=disp.pyme_id, maquina_id=disp.maquina_id,
                                                       token_hash=hash_de_token(token), activo=activo))

    def dispositivos(self, *registrados: tuple[str, Dispositivo, bool]):
        for token, disp, activo in registrados:
            self._sembrar(token, disp, activo)
        return RepositorioDispositivosSQL(self._motor)

    def lecturas(self, *dispositivos: Dispositivo):
        for disp in dispositivos:  # lectura.dispositivo_id es clave foránea
            self._sembrar(f"token-{disp.id}", disp)
        return RepositorioLecturasSQL(self._motor)

    def rechazos(self):
        return RegistroDeRechazosSQL(self._motor)

    def rechazos_registrados(self) -> list[tuple[str | None, str, int]]:
        with self._motor.connect() as c:
            return [(f.clave, f.motivo, f.conteo) for f in c.execute(text("select clave, motivo, conteo from rechazo_agregado order by id"))]


@pytest.fixture(scope="module")
def motor_postgres():
    if not HAY_BASE:
        pytest.skip("requiere PostgreSQL (pruebas/ejecutar_servicio.sh)")
    from ms_telemetria.arranque.base_de_datos import url_base_de_datos
    cfg = Config(str(RAIZ / "alembic.ini"))
    cfg.set_main_option("script_location", str(RAIZ / "migraciones"))
    cfg.set_main_option("version_locations", str(RAIZ / "migraciones" / "versiones"))
    motor = create_engine(url_base_de_datos())
    with motor.connect() as conexion:                 # DT-32: Alembic comparte ESTA conexión, no abre una huérfana
        cfg.attributes["connection"] = conexion
        command.upgrade(cfg, "head")
    try:
        yield motor
    finally:
        with motor.connect() as conexion:
            cfg.attributes["connection"] = conexion
            command.downgrade(cfg, "base")
        motor.dispose()


@pytest.fixture(params=["memoria", "postgres"])
def fabrica(request):
    if request.param == "memoria":
        return FabricaMemoria()
    return FabricaPostgres(request.getfixturevalue("motor_postgres"))


@pytest.fixture
def ahora() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0) - timedelta(hours=1)


def lectura_entrante(disp: Dispositivo, marca: datetime, **valores: float) -> LecturaEntrante:
    return LecturaEntrante(dispositivo_id=disp.id, marca_de_tiempo=marca, valores=valores or {"vibracion_mm_s": 7.8})
