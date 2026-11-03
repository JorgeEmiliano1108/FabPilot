"""TL-3: el arranque elige el adaptador por clave de configuración; el dominio no ramifica por proveedor."""
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from ms_telemetria.adaptadores.salida import memoria
from ms_telemetria.adaptadores.salida.repositorios import RepositorioLecturasSQL
from ms_telemetria.arranque.principal import crear_persistencia, montar
from ms_telemetria.dominio.casos_de_uso import ConsultarLecturas, RecibirLectura, RegistrarRechazoDeEsquema, hash_de_token
from ms_telemetria.dominio.modelos import Dispositivo


def test_la_clave_memoria_entrega_los_adaptadores_de_memoria():
    dispositivos, lecturas, rechazos = crear_persistencia("memoria")
    assert isinstance(dispositivos, memoria.RepositorioDispositivosMemoria)
    assert isinstance(lecturas, memoria.RepositorioLecturasMemoria)
    assert isinstance(rechazos, memoria.RegistroDeRechazosMemoria)


def test_la_clave_postgres_entrega_los_adaptadores_sql_sin_conectar():
    _, lecturas, _ = crear_persistencia("postgres", motor=object())
    assert isinstance(lecturas, RepositorioLecturasSQL)


def test_una_clave_desconocida_falla_nombrando_las_validas():
    with pytest.raises(RuntimeError, match="memoria.*postgres|postgres.*memoria"):
        crear_persistencia("mongo")


def test_la_misma_aplicacion_ingiere_con_los_adaptadores_de_memoria():
    dispositivos, lecturas, rechazos = crear_persistencia("memoria")
    dispositivos.registrar(hash_de_token("tok-1"), Dispositivo(id="sim-01", pyme_id=1, maquina_id=7))
    app = montar(RecibirLectura(dispositivos, lecturas, rechazos), ConsultarLecturas(lecturas),
                 RegistrarRechazoDeEsquema(dispositivos, rechazos), {})
    cuerpo = {"dispositivo_id": "sim-01", "marca_de_tiempo": datetime.now(timezone.utc).isoformat(), "valores": {"vibracion_mm_s": 7.8}}

    r = TestClient(app).post("/v1/ingesta/lecturas", json=cuerpo, headers={"Authorization": "Bearer tok-1"})

    assert r.status_code == 201 and r.json() == {"id": "L-1"}
