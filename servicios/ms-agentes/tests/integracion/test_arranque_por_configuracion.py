"""TL-3: el arranque elige los adaptadores por clave de configuración; el dominio no ramifica por proveedor."""
from datetime import datetime, timedelta, timezone

import pytest

from ms_agentes.adaptadores.salida import memoria
from ms_agentes.adaptadores.salida.clientes_http import ClienteNucleo, ClientePrediccion, ClienteTelemetria
from ms_agentes.adaptadores.salida.grafo_langgraph import EjecutorLangGraph
from ms_agentes.adaptadores.salida.modelo_nim import ModeloNim
from ms_agentes.adaptadores.salida.modelo_y_trazas import TrazadorEnLog
from ms_agentes.arranque.principal import crear_adaptadores
from ms_agentes.dominio.casos_de_uso import EjecutarDiagnostico
from ms_agentes.dominio.herramientas import HerramientasDeAlerta
from ms_agentes.dominio.modelos import ContextoDeAlerta, EstadoDiagnostico, LecturaResumen, ParoResumen, Repuesto, Riesgo

from tests.claves import PARES


@pytest.fixture
def en_desarrollo(monkeypatch):
    """DT-29: los adaptadores de memoria solo arrancan con MODO=desarrollo."""
    monkeypatch.setenv("MODO", "desarrollo")

AHORA = datetime(2026, 10, 25, 14, 0, tzinfo=timezone.utc)


def test_la_clave_memoria_entrega_los_adaptadores_de_memoria(en_desarrollo):
    a = crear_adaptadores("memoria")
    assert isinstance(a.lecturas, memoria.LectorDeLecturasMemoria) and isinstance(a.riesgo, memoria.ConsultorDeRiesgoMemoria)
    assert isinstance(a.paros, memoria.LectorDeHistorialParosMemoria) and isinstance(a.repuestos, memoria.BuscadorDeRepuestosMemoria)
    assert isinstance(a.borradores, memoria.CreadorDeBorradoresMemoria) and isinstance(a.modelo, memoria.ModeloDeLenguajeMemoria)
    assert isinstance(a.trazador, memoria.TrazadorMemoria)


def test_la_clave_http_entrega_los_adaptadores_actuales_sin_conectar(monkeypatch):
    monkeypatch.setenv("JWT_SA_02_PRIVADA", _pem_privada(PARES["SA-02"]))
    monkeypatch.setenv("NIM_API_KEY", "clave-de-prueba")
    monkeypatch.delenv("LANGSMITH_API_KEY", raising=False)
    a = crear_adaptadores("http")
    assert isinstance(a.lecturas, ClienteTelemetria) and isinstance(a.riesgo, ClientePrediccion)
    assert isinstance(a.paros, ClienteNucleo) and a.paros is a.repuestos is a.borradores
    assert isinstance(a.modelo, ModeloNim) and isinstance(a.trazador, TrazadorEnLog)


def test_el_arranque_http_expone_un_proveedor_de_nombres_de_la_pyme(monkeypatch):
    monkeypatch.setenv("JWT_SA_02_PRIVADA", _pem_privada(PARES["SA-02"]))
    monkeypatch.setenv("NIM_API_KEY", "clave-de-prueba")
    monkeypatch.delenv("LANGSMITH_API_KEY", raising=False)
    monkeypatch.setattr(ClienteNucleo, "nombres", lambda self, pyme_id: frozenset({"Marco Díaz"}))

    a = crear_adaptadores("http")

    assert a.nombres(1) == frozenset({"Marco Díaz"})


def test_una_clave_desconocida_falla_nombrando_las_validas():
    with pytest.raises(RuntimeError, match="http.*memoria|memoria.*http"):
        crear_adaptadores("autogen")


def test_el_mismo_dominio_diagnostica_con_todos_los_adaptadores_de_memoria(en_desarrollo):
    a = crear_adaptadores("memoria")
    a.lecturas.sembrar(1, 7, LecturaResumen(id="L-1", marca_de_tiempo=AHORA - timedelta(hours=1), valores={"vibracion_mm_s": 7.8}))
    a.riesgo.sembrar(1, 7, Riesgo(valor=0.82, umbral=0.70))
    a.paros.sembrar(1, 7, ParoResumen(id="P-318", inicio=AHORA - timedelta(days=10), fin=None, tipo="no_planificado", causa="Ruido en husillo"))
    a.repuestos.sembrar(1, Repuesto(id=5, nombre="Rodamiento 6205-2RS", precio=1250.0))
    ejecutar = EjecutarDiagnostico(EjecutorLangGraph(a.modelo), a.trazador,
                                   lambda ctx: HerramientasDeAlerta(ctx, a.lecturas, a.riesgo, a.paros, a.repuestos, a.borradores, ahora=lambda: AHORA),
                                   registro=a.registro)

    resultado = ejecutar(ContextoDeAlerta(pyme_id=1, maquina_id=7, alerta_id=42))

    assert resultado.diagnostico.estado is EstadoDiagnostico.COMPLETO and resultado.borrador_id == "B-1"
    assert a.borradores.creados == [("B-1", 1, 42, 5, 1, "borrador")] and len(a.trazador.trazas) == 1


# ADR 0006 v2 (D-e): las claves se cargan al arrancar; una que no es Ed25519 impide arrancar y el error no la muestra.
def _pem_privada(clave):
    from cryptography.hazmat.primitives import serialization as s
    return clave.private_bytes(s.Encoding.PEM, s.PrivateFormat.PKCS8, s.NoEncryption()).decode()


def _pem_publica(clave):
    from cryptography.hazmat.primitives import serialization as s
    return clave.public_key().public_bytes(s.Encoding.PEM, s.PublicFormat.SubjectPublicKeyInfo).decode()


def test_la_privada_y_la_publica_se_cargan_desde_archivo(monkeypatch, tmp_path):
    from ms_agentes.arranque.config import clave_privada, claves_publicas
    (tmp_path / "k").write_text(_pem_privada(PARES["SA-02"]) + "\n")
    (tmp_path / "p").write_text(_pem_publica(PARES["SA-01"]) + "\n")
    monkeypatch.setenv("JWT_SA_02_PRIVADA_FILE", str(tmp_path / "k"))
    monkeypatch.setenv("JWT_SA_01_PUBLICA_FILE", str(tmp_path / "p"))
    assert clave_privada("SA-02").public_key().public_bytes_raw() == PARES["SA-02"].public_key().public_bytes_raw()
    assert claves_publicas()["SA-01"].public_bytes_raw() == PARES["SA-01"].public_key().public_bytes_raw()


def test_sin_privada_el_arranque_http_falla(monkeypatch):
    monkeypatch.delenv("JWT_SA_02_PRIVADA", raising=False)
    monkeypatch.delenv("JWT_SA_02_PRIVADA_FILE", raising=False)
    with pytest.raises(RuntimeError, match="JWT_SA_02_PRIVADA"):
        crear_adaptadores("http")


@pytest.mark.parametrize("variable,funcion", [("JWT_SA_02_PRIVADA", "privada"), ("JWT_SA_01_PUBLICA", "publica")])
@pytest.mark.parametrize("contenido", ["texto-que-no-es-pem", "rsa"])
def test_una_clave_que_no_es_ed25519_impide_arrancar_sin_mostrar_su_contenido(monkeypatch, variable, funcion, contenido):
    from cryptography.hazmat.primitives.asymmetric import rsa
    from ms_agentes.arranque.config import clave_privada, claves_publicas
    if contenido == "rsa":
        otra = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        contenido = _pem_privada(otra) if funcion == "privada" else _pem_publica(otra)
    monkeypatch.setenv(variable, contenido)
    with pytest.raises(RuntimeError, match=f"{variable} no es una clave (privada|pública) Ed25519") as e:
        clave_privada("SA-02") if funcion == "privada" else claves_publicas()
    assert contenido not in str(e.value)


# DT-29 / PL-10 (A02:2025, A10:2025): una configuración que active la memoria por error en producción debe fallar al arrancar, no en silencio.
@pytest.mark.parametrize("valor", [None, "produccion", "", "Desarrollo", "desarrollo ", "1"])
def test_la_memoria_solo_arranca_con_el_valor_exacto_desarrollo_y_el_error_nombra_la_bandera(monkeypatch, valor):
    if valor is None:
        monkeypatch.delenv("MODO", raising=False)
    else:
        monkeypatch.setenv("MODO", valor)
    with pytest.raises(RuntimeError, match=r"MODO=desarrollo"):
        crear_adaptadores("memoria")


def test_arrancar_con_memoria_en_la_configuracion_y_sin_la_bandera_falla(monkeypatch):
    monkeypatch.delenv("MODO", raising=False)
    monkeypatch.setenv("ADAPTADORES", "memoria")
    with pytest.raises(RuntimeError, match=r"MODO=desarrollo"):
        __import__("ms_agentes.arranque.principal", fromlist=["x"]).construir_ejecutor()


def test_las_claves_de_produccion_no_exigen_la_bandera(monkeypatch):
    monkeypatch.delenv("MODO", raising=False)
    monkeypatch.delenv("LANGSMITH_API_KEY", raising=False)
    monkeypatch.setenv("NIM_API_KEY", "clave-de-prueba")
    monkeypatch.setenv("JWT_SA_02_PRIVADA", _pem_privada(PARES["SA-02"]))
    crear_adaptadores("http")
