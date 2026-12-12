"""TL-3: el arranque elige los adaptadores por clave de configuración; el dominio no ramifica por proveedor."""
from datetime import datetime, timedelta, timezone

import pytest

from ms_prediccion.adaptadores.salida import memoria
from ms_prediccion.adaptadores.salida.clientes_http import ClienteAlertasNucleo, ClienteTelemetria
from ms_prediccion.adaptadores.salida.modelo_y_almacen import AlmacenEnMemoria
from ms_prediccion.arranque.principal import crear_adaptadores, crear_app
from ms_prediccion.dominio.casos_de_uso import EvaluarLote, EvaluarMaquina
from ms_prediccion.dominio.modelos import LecturaResumen, MaquinaAEvaluar


@pytest.fixture
def en_desarrollo(monkeypatch):
    """DT-29: los adaptadores de memoria solo arrancan con MODO=desarrollo."""
    monkeypatch.setenv("MODO", "desarrollo")

from tests.claves import PARES

AHORA = datetime(2026, 10, 25, 14, 0, tzinfo=timezone.utc)


class ModeloFijo:
    def puntuar(self, lecturas):
        return 0.9


def test_la_clave_memoria_entrega_los_adaptadores_de_memoria(en_desarrollo):
    lecturas, _, alertas, almacen = crear_adaptadores("memoria")
    assert isinstance(lecturas, memoria.ProveedorDeLecturasMemoria)
    assert isinstance(alertas, memoria.PublicadorDeAlertasMemoria)
    assert isinstance(almacen, AlmacenEnMemoria)


def test_la_clave_http_entrega_los_clientes_sin_conectar(monkeypatch):
    monkeypatch.setenv("JWT_SA_03_PRIVADA", _pem_privada(PARES["SA-03"]))
    lecturas, _, alertas, _ = crear_adaptadores("http")
    assert isinstance(lecturas, ClienteTelemetria) and isinstance(alertas, ClienteAlertasNucleo)


def test_una_clave_desconocida_falla_nombrando_las_validas():
    with pytest.raises(RuntimeError, match="http.*memoria|memoria.*http"):
        crear_adaptadores("kafka")


def test_el_lote_queda_disponible_para_el_temporizador_externo(monkeypatch):
    """ADR 0014/0055: crear_app expone el lote compuesto y lo protege con clave compartida."""
    monkeypatch.setenv("JWT_SA_03_PRIVADA", _pem_privada(PARES["SA-03"]))
    monkeypatch.delenv("LOTE_CLAVE", raising=False)

    from ms_prediccion.dominio.casos_de_uso import DispararLote
    app = crear_app()

    assert isinstance(app.state.evaluar_lote, EvaluarLote)
    assert isinstance(app.state.disparar_lote, DispararLote)
    from fastapi.testclient import TestClient
    cliente = TestClient(app)
    assert cliente.get("/v1/salud").status_code == 200
    assert cliente.post("/v1/lote").status_code == 503  # sin clave configurada: fallback cerrado


def test_el_mismo_caso_de_uso_evalua_con_los_adaptadores_de_memoria(en_desarrollo):
    lecturas, _, alertas, almacen = crear_adaptadores("memoria")
    lecturas.sembrar(1, 7, LecturaResumen(id="L-1", marca_de_tiempo=AHORA - timedelta(hours=1), valores={"vibracion_mm_s": 7.8}))

    puntaje = EvaluarMaquina(lecturas, ModeloFijo(), alertas, almacen, ahora=lambda: AHORA)(MaquinaAEvaluar(pyme_id=1, maquina_id=7, umbral=0.7))

    assert puntaje is not None
    assert puntaje.supera_el_umbral and alertas.creadas == [puntaje] and almacen.obtener(1, 7) == puntaje


# ADR 0006 v2 (D-e): las claves se cargan al arrancar; una que no es Ed25519 impide arrancar y el error no la muestra.
def _pem_privada(clave):
    from cryptography.hazmat.primitives import serialization as s
    return clave.private_bytes(s.Encoding.PEM, s.PrivateFormat.PKCS8, s.NoEncryption()).decode()


def _pem_publica(clave):
    from cryptography.hazmat.primitives import serialization as s
    return clave.public_key().public_bytes(s.Encoding.PEM, s.PublicFormat.SubjectPublicKeyInfo).decode()


def test_la_privada_y_la_publica_se_cargan_desde_archivo(monkeypatch, tmp_path):
    from ms_prediccion.arranque.config import clave_privada, claves_publicas
    (tmp_path / "k").write_text(_pem_privada(PARES["SA-03"]) + "\n")
    (tmp_path / "p").write_text(_pem_publica(PARES["SA-02"]) + "\n")
    monkeypatch.setenv("JWT_SA_03_PRIVADA_FILE", str(tmp_path / "k"))
    monkeypatch.setenv("JWT_SA_02_PUBLICA_FILE", str(tmp_path / "p"))
    assert clave_privada("SA-03").public_key().public_bytes_raw() == PARES["SA-03"].public_key().public_bytes_raw()
    assert claves_publicas()["SA-02"].public_bytes_raw() == PARES["SA-02"].public_key().public_bytes_raw()


def test_sin_privada_el_arranque_http_falla(monkeypatch):
    monkeypatch.delenv("JWT_SA_03_PRIVADA", raising=False)
    monkeypatch.delenv("JWT_SA_03_PRIVADA_FILE", raising=False)
    with pytest.raises(RuntimeError, match="JWT_SA_03_PRIVADA"):
        crear_adaptadores("http")


@pytest.mark.parametrize("variable,funcion", [("JWT_SA_03_PRIVADA", "privada"), ("JWT_SA_02_PUBLICA", "publica")])
@pytest.mark.parametrize("contenido", ["texto-que-no-es-pem", "rsa"])
def test_una_clave_que_no_es_ed25519_impide_arrancar_sin_mostrar_su_contenido(monkeypatch, variable, funcion, contenido):
    from cryptography.hazmat.primitives.asymmetric import rsa
    from ms_prediccion.arranque.config import clave_privada, claves_publicas
    if contenido == "rsa":
        otra = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        contenido = _pem_privada(otra) if funcion == "privada" else _pem_publica(otra)
    monkeypatch.setenv(variable, contenido)
    with pytest.raises(RuntimeError, match=f"{variable} no es una clave (privada|pública) Ed25519") as e:
        clave_privada("SA-03") if funcion == "privada" else claves_publicas()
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
        __import__("ms_prediccion.arranque.principal", fromlist=["x"]).construir_casos_de_uso()


def test_las_claves_de_produccion_no_exigen_la_bandera(monkeypatch):
    monkeypatch.delenv("MODO", raising=False)
    monkeypatch.setenv("JWT_SA_03_PRIVADA", _pem_privada(PARES["SA-03"]))
    crear_adaptadores("http")
