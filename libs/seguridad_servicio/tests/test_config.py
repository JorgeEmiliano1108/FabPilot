"""Configuración por entorno y claves (ADR 0006 v2): el perfil decide qué cuentas entran y un PEM inválido no arranca el servicio."""
import logging

import pytest
from cryptography.hazmat.primitives import serialization

from seguridad_servicio import config
from seguridad_servicio.pruebas.claves import PARES


def pem_publica(cuenta: str) -> str:
    """PEM en memoria: la prueba nunca escribe una clave en el repositorio."""
    return PARES[cuenta].public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()


def test_leer_prefiere_el_archivo_del_secreto(tmp_path, monkeypatch):
    ruta = tmp_path / "clave"
    ruta.write_text("desde-archivo\n")
    monkeypatch.setenv("ALGO", "desde-entorno")
    monkeypatch.setenv("ALGO_FILE", str(ruta))
    assert config.leer("ALGO") == "desde-archivo"


def test_leer_obligatorio_falla_si_no_hay_valor(monkeypatch):
    monkeypatch.delenv("FALTA", raising=False)
    monkeypatch.delenv("FALTA_FILE", raising=False)
    with pytest.raises(RuntimeError, match="FALTA"):
        config.leer("FALTA", obligatorio=True)


def test_claves_publicas_solo_acepta_las_cuentas_del_perfil(monkeypatch):
    monkeypatch.setattr(config, "PERFIL", {"cuentas_entrantes": ("SA-01", "SA-03")})
    monkeypatch.setenv("JWT_SA_01_PUBLICA", pem_publica("SA-01"))
    monkeypatch.setenv("JWT_SA_03_PUBLICA", pem_publica("SA-03"))
    publicas = config.claves_publicas()
    assert set(publicas) == {"SA-01", "SA-03"}
    assert publicas["SA-01"].public_bytes_raw() == PARES["SA-01"].public_key().public_bytes_raw()


def test_un_pem_publico_con_saltos_escapados_se_carga(monkeypatch):
    """El dashboard de Render conserva los saltos de un PEM como `\\n` literal (fallo del despliegue)."""
    monkeypatch.setattr(config, "PERFIL", {"cuentas_entrantes": ("SA-01",)})
    monkeypatch.setenv("JWT_SA_01_PUBLICA", pem_publica("SA-01").replace("\n", "\\n"))
    publicas = config.claves_publicas()
    assert publicas["SA-01"].public_bytes_raw() == PARES["SA-01"].public_key().public_bytes_raw()


def test_un_pem_publico_con_doble_escape_se_carga(monkeypatch):
    """El dashboard de Render puede conservar los saltos como `\\\\n` (dos barras y una n)."""
    monkeypatch.setattr(config, "PERFIL", {"cuentas_entrantes": ("SA-01",)})
    monkeypatch.setenv("JWT_SA_01_PUBLICA", pem_publica("SA-01").replace("\n", "\\\\n"))
    publicas = config.claves_publicas()
    assert publicas["SA-01"].public_bytes_raw() == PARES["SA-01"].public_key().public_bytes_raw()


@pytest.mark.parametrize("nombre,valor", [
    ("base64_sin_cabeceras", "".join(pem_publica("SA-01").splitlines()[1:-1])),
    ("caracteres_invisibles", pem_publica("SA-01").replace("\n", "\u200b\n")),
    ("privada_en_campo_publica", PARES["SA-01"].private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    ).decode()),
])
def test_una_publica_deformada_por_el_dashboard_tambien_carga(monkeypatch, nombre, valor):
    monkeypatch.setattr(config, "PERFIL", {"cuentas_entrantes": ("SA-01",)})
    monkeypatch.setenv("JWT_SA_01_PUBLICA", valor)
    publicas = config.claves_publicas()
    assert publicas["SA-01"].public_bytes_raw() == PARES["SA-01"].public_key().public_bytes_raw()


def test_claves_publicas_omite_las_que_no_estan_configuradas(monkeypatch):
    monkeypatch.setattr(config, "PERFIL", {"cuentas_entrantes": ("SA-01", "SA-02")})
    monkeypatch.delenv("JWT_SA_01_PUBLICA", raising=False)
    monkeypatch.delenv("JWT_SA_02_PUBLICA", raising=False)
    assert config.claves_publicas() == {}


def test_un_pem_invalido_no_arranca_y_no_muestra_la_clave(monkeypatch):
    monkeypatch.setattr(config, "PERFIL", {"cuentas_entrantes": ("SA-01",)})
    monkeypatch.setenv("JWT_SA_01_PUBLICA", "no-es-un-pem-secreto")
    with pytest.raises(RuntimeError) as exc:
        config.claves_publicas()
    assert "JWT_SA_01_PUBLICA" in str(exc.value)
    assert "no-es-un-pem-secreto" not in str(exc.value)


def test_una_privada_con_saltos_escapados_firma_como_la_original(monkeypatch):
    """Lo mismo para la privada con la que el servicio firma sus tokens."""
    original = PARES["SA-02"]
    pem = original.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    ).decode()
    monkeypatch.setenv("JWT_SA_02_PRIVADA", pem.replace("\n", "\\n"))
    monkeypatch.delenv("JWT_SA_02_PRIVADA_FILE", raising=False)
    assert config.clave_privada("SA-02").public_key().public_bytes_raw() == original.public_key().public_bytes_raw()


def test_una_privada_con_doble_escape_firma_como_la_original(monkeypatch):
    """La privada con la que el servicio firma también puede venir con `\\\\n` del dashboard."""
    original = PARES["SA-02"]
    pem = original.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    ).decode()
    monkeypatch.setenv("JWT_SA_02_PRIVADA", pem.replace("\n", "\\\\n"))
    monkeypatch.delenv("JWT_SA_02_PRIVADA_FILE", raising=False)
    assert config.clave_privada("SA-02").public_key().public_bytes_raw() == original.public_key().public_bytes_raw()


def test_clave_privada_obligatoria(monkeypatch):
    monkeypatch.delenv("JWT_SA_03_PRIVADA", raising=False)
    monkeypatch.delenv("JWT_SA_03_PRIVADA_FILE", raising=False)
    with pytest.raises(RuntimeError, match="JWT_SA_03_PRIVADA"):
        config.clave_privada("SA-03")


def test_modo_desarrollo_es_obligatorio_para_los_adaptadores_de_memoria(monkeypatch, caplog):
    monkeypatch.delenv("MODO", raising=False)
    monkeypatch.delenv("MODO_FILE", raising=False)
    with pytest.raises(RuntimeError, match="MODO=desarrollo"):
        config.exigir_modo_desarrollo("PERSISTENCIA", "memoria")
    monkeypatch.setenv("MODO", "desarrollo")
    caplog.set_level(logging.WARNING)
    config.exigir_modo_desarrollo("PERSISTENCIA", "memoria")
    assert "no se guardan" in caplog.text
