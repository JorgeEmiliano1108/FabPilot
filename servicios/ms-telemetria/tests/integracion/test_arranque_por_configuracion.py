"""TL-3: el arranque elige el adaptador por clave de configuración; el dominio no ramifica por proveedor."""
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from ms_telemetria.adaptadores.salida import memoria
from ms_telemetria.adaptadores.salida.repositorios import RepositorioLecturasSQL
from ms_telemetria.arranque.principal import crear_persistencia, montar
from ms_telemetria.dominio.casos_de_uso import ConsultarLecturas, RecibirLectura, RegistrarRechazoDeEsquema, ResumirCalidad, hash_de_token
from ms_telemetria.dominio.modelos import Dispositivo


@pytest.fixture
def en_desarrollo(monkeypatch):
    """DT-29: los adaptadores de memoria solo arrancan con MODO=desarrollo."""
    monkeypatch.setenv("MODO", "desarrollo")


def test_la_clave_memoria_entrega_los_adaptadores_de_memoria(en_desarrollo):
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


def test_la_misma_aplicacion_ingiere_con_los_adaptadores_de_memoria(en_desarrollo):
    dispositivos, lecturas, rechazos = crear_persistencia("memoria")
    dispositivos.sembrar(hash_de_token("tok-1"), Dispositivo(id="sim-01", pyme_id=1, maquina_id=7))
    app = montar(RecibirLectura(dispositivos, lecturas, rechazos), ConsultarLecturas(lecturas),
                 ResumirCalidad(rechazos), RegistrarRechazoDeEsquema(dispositivos, rechazos), {})
    cuerpo = {"dispositivo_id": "sim-01", "marca_de_tiempo": datetime.now(timezone.utc).isoformat(), "valores": {"vibracion_mm_s": 7.8}}

    r = TestClient(app).post("/v1/ingesta/lecturas", json=cuerpo, headers={"Authorization": "Bearer tok-1"})

    assert r.status_code == 201 and r.json() == {"id": "L-1"}


# ADR 0006 v2 (D-e): las públicas se cargan al arrancar desde JWT_SA_0X_PUBLICA(_FILE); una clave que no es Ed25519 impide arrancar.
def _pem_publica(clave):
    from cryptography.hazmat.primitives import serialization as s
    return clave.public_key().public_bytes(s.Encoding.PEM, s.PublicFormat.SubjectPublicKeyInfo).decode()


def test_las_publicas_se_cargan_desde_archivo_y_verifican(monkeypatch, tmp_path):
    from ms_telemetria.arranque.config import claves_publicas
    from tests.claves import PARES
    for c in ("SA-01", "SA-02", "SA-03"):
        monkeypatch.delenv(f"JWT_{c.replace('-', '_')}_PUBLICA", raising=False)
    archivo = tmp_path / "pub"
    archivo.write_text(_pem_publica(PARES["SA-02"]) + "\n")
    monkeypatch.setenv("JWT_SA_02_PUBLICA_FILE", str(archivo))
    publicas = claves_publicas()
    assert set(publicas) == {"SA-02"}
    assert publicas["SA-02"].public_bytes_raw() == PARES["SA-02"].public_key().public_bytes_raw()


@pytest.mark.parametrize("contenido", ["texto-que-no-es-pem", "rsa"])
def test_una_publica_que_no_es_ed25519_impide_arrancar_sin_mostrar_su_contenido(monkeypatch, contenido):
    from cryptography.hazmat.primitives.asymmetric import rsa
    from ms_telemetria.arranque.config import claves_publicas
    if contenido == "rsa":
        contenido = _pem_publica(rsa.generate_private_key(public_exponent=65537, key_size=2048))
    monkeypatch.setenv("JWT_SA_01_PUBLICA", contenido)
    with pytest.raises(RuntimeError, match="JWT_SA_01_PUBLICA no es una clave pública Ed25519") as e:
        claves_publicas()
    assert contenido not in str(e.value)


# DT-29 / PL-10 (A02:2025, A10:2025): una configuración que active la memoria por error en producción debe fallar al arrancar, no en silencio.
@pytest.mark.parametrize("valor", [None, "produccion", "", "Desarrollo", "desarrollo ", "1"])
def test_la_memoria_solo_arranca_con_el_valor_exacto_desarrollo_y_el_error_nombra_la_bandera(monkeypatch, valor):
    if valor is None:
        monkeypatch.delenv("MODO", raising=False)
    else:
        monkeypatch.setenv("MODO", valor)
    with pytest.raises(RuntimeError, match=r"MODO=desarrollo"):
        crear_persistencia("memoria")


def test_arrancar_con_memoria_en_la_configuracion_y_sin_la_bandera_falla(monkeypatch):
    monkeypatch.delenv("MODO", raising=False)
    monkeypatch.setenv("PERSISTENCIA", "memoria")
    with pytest.raises(RuntimeError, match=r"MODO=desarrollo"):
        __import__("ms_telemetria.arranque.principal", fromlist=["x"]).crear_app()


def test_las_claves_de_produccion_no_exigen_la_bandera(monkeypatch):
    monkeypatch.delenv("MODO", raising=False)
    crear_persistencia("postgres", motor=object())


@pytest.mark.parametrize("valor", ["0", "-3", "treinta", ""])
def test_una_edad_maxima_no_valida_impide_arrancar(monkeypatch, valor):
    """DT-68: un límite mal escrito no puede convertirse en «sin límite»."""
    from ms_telemetria.arranque.principal import edad_maxima_de_lectura

    monkeypatch.setenv("LECTURA_EDAD_MAXIMA_DIAS", valor)
    with pytest.raises(RuntimeError, match="LECTURA_EDAD_MAXIMA_DIAS"):
        edad_maxima_de_lectura()


def test_la_edad_maxima_se_ajusta_por_entorno(monkeypatch):
    from ms_telemetria.arranque.principal import edad_maxima_de_lectura

    monkeypatch.delenv("LECTURA_EDAD_MAXIMA_DIAS", raising=False)
    assert edad_maxima_de_lectura().days == 30
    monkeypatch.setenv("LECTURA_EDAD_MAXIMA_DIAS", "400")
    assert edad_maxima_de_lectura().days == 400
