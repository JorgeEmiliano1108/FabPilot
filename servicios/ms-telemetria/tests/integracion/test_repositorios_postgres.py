"""Adaptadores de salida contra PostgreSQL real (migraciones incluidas). Se omite sin TEST_DB_HOST."""
import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

from ms_telemetria.adaptadores.salida.repositorios import RegistroDeRechazosSQL, RepositorioDispositivosSQL, RepositorioLecturasSQL
from ms_telemetria.dominio.casos_de_uso import hash_de_token
from ms_telemetria.dominio.modelos import Dispositivo, LecturaEntrante

pytestmark = pytest.mark.skipif(not os.environ.get("DB_HOST"), reason="requiere PostgreSQL (pruebas/ejecutar_servicio.sh)")
AHORA = datetime.now(timezone.utc)


@pytest.fixture(scope="module")
def motor():
    from ms_telemetria.arranque.base_de_datos import url_base_de_datos
    raiz = __import__("pathlib").Path(__file__).resolve().parents[2]
    cfg = Config(str(raiz / "alembic.ini"))
    cfg.set_main_option("script_location", str(raiz / "migraciones"))
    cfg.set_main_option("version_locations", str(raiz / "migraciones" / "versiones"))
    command.upgrade(cfg, "head")
    m = create_engine(url_base_de_datos())
    with m.begin() as c:
        c.execute(text("insert into dispositivo(id,pyme_id,maquina_id,token_hash) values ('sim-01',1,7,:h),('sim-02',2,9,:h2)"),
                  {"h": hash_de_token("tok-1"), "h2": hash_de_token("tok-2")})
    yield m
    m.dispose()  # DT-32: sin esto la conexión se cierra al recolectar basura y pytest avisa de un ResourceWarning
    command.downgrade(cfg, "base")


def test_busca_dispositivo_por_hash(motor):
    repo = RepositorioDispositivosSQL(motor)
    assert repo.buscar_por_hash_de_token(hash_de_token("tok-1")) == Dispositivo(id="sim-01", pyme_id=1, maquina_id=7)
    assert repo.buscar_por_hash_de_token(hash_de_token("nope")) is None


def test_guarda_y_lista_solo_de_su_pyme_y_maquina(motor):
    lecturas = RepositorioLecturasSQL(motor)
    d1, d2 = Dispositivo(id="sim-01", pyme_id=1, maquina_id=7), Dispositivo(id="sim-02", pyme_id=2, maquina_id=9)
    g = lecturas.guardar(d1, LecturaEntrante(dispositivo_id="sim-01", marca_de_tiempo=AHORA, valores={"vibracion_mm_s": 7.8}))
    lecturas.guardar(d2, LecturaEntrante(dispositivo_id="sim-02", marca_de_tiempo=AHORA, valores={"vibracion_mm_s": 1.0}))
    visibles = lecturas.listar(1, 7, AHORA - timedelta(hours=1), AHORA + timedelta(hours=1), 10)
    assert [x.id for x in visibles] == [g.id] and visibles[0].valores == {"vibracion_mm_s": 7.8}
    assert lecturas.listar(2, 7, AHORA - timedelta(hours=1), AHORA + timedelta(hours=1), 10) == []  # aislamiento por PYME


def test_registra_rechazos_agregados(motor):
    """DT-58: varias peticiones del mismo minuto suman el conteo en una sola fila."""
    r = RegistroDeRechazosSQL(motor)
    motivo = f"prueba-{uuid4().hex[:8]}"
    for _ in range(3):
        r.registrar("sim-01", motivo)
    with motor.connect() as c:
        assert c.execute(text("select count(*) from rechazo_agregado where motivo=:m"), {"m": motivo}).scalar() == 1
        assert c.execute(text("select conteo from rechazo_agregado where motivo=:m"), {"m": motivo}).scalar() == 3


def test_registra_un_dispositivo_y_lo_encuentra_por_su_hash(motor):
    """DT-80: el alta por el puerto deja la misma fila que la ingesta busca."""
    d = RepositorioDispositivosSQL(motor)
    d.registrar("sim-03", 1, 8, hash_de_token("tok-3"))
    assert d.buscar_por_hash_de_token(hash_de_token("tok-3")) == Dispositivo(id="sim-03", pyme_id=1, maquina_id=8)


def test_resumen_de_calidad_une_aceptadas_y_rechazos_por_maquina(motor):
    """ND-03: aceptadas de `lectura`, rechazadas del agregado, filtrado por PYME."""
    hash_ = hash_de_token("tok-cal")
    RepositorioDispositivosSQL(motor).registrar("sim-cal", 1, 11, hash_)
    RepositorioLecturasSQL(motor).guardar(
        Dispositivo(id="sim-cal", pyme_id=1, maquina_id=11),
        LecturaEntrante(dispositivo_id="sim-cal", marca_de_tiempo=AHORA, valores={"vibracion_mm_s": 1.0}))
    rechazos = RegistroDeRechazosSQL(motor)
    for _ in range(2):
        rechazos.registrar("sim-cal", "fuera de esquema: valores")
    calidad = next(x for x in rechazos.calidad(1, AHORA - timedelta(hours=1), AHORA + timedelta(hours=1))
                   if x.maquina_id == 11)  # la base compartida del módulo tiene más Máquinas
    assert (calidad.aceptadas, calidad.rechazadas) == (1, 2)
    assert calidad.motivos[0].motivo == "fuera de esquema: valores" and calidad.motivos[0].conteo == 2
    assert all(x.maquina_id != 11 for x in rechazos.calidad(2, AHORA - timedelta(hours=1), AHORA + timedelta(hours=1)))  # aislamiento
