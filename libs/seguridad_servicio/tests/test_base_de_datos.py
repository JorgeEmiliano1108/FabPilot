"""DSN de PostgreSQL: el perfil pone los valores por defecto y el secreto puede venir de un archivo."""
import pytest

from seguridad_servicio import base_de_datos


def test_url_base_de_datos_usa_el_perfil_y_el_entorno(monkeypatch):
    monkeypatch.setattr(base_de_datos, "USUARIO_POR_DEFECTO", "svc_x")
    monkeypatch.setattr(base_de_datos, "HOST_POR_DEFECTO", "postgres-x")
    monkeypatch.setattr(base_de_datos, "NOMBRE_POR_DEFECTO", "x")
    monkeypatch.setenv("DB_PASSWORD", "secreto")
    assert base_de_datos.url_base_de_datos() == "postgresql+psycopg://svc_x:secreto@postgres-x:5432/x"


def test_url_base_de_datos_lee_el_secreto_de_un_archivo(tmp_path, monkeypatch):
    ruta = tmp_path / "password"
    ruta.write_text("desde-archivo\n")
    monkeypatch.setenv("DB_PASSWORD_FILE", str(ruta))
    assert "desde-archivo@" in base_de_datos.url_base_de_datos()


def test_url_base_de_datos_sin_contrasena_falla(monkeypatch):
    monkeypatch.delenv("DB_PASSWORD", raising=False)
    monkeypatch.delenv("DB_PASSWORD_FILE", raising=False)
    with pytest.raises(RuntimeError, match="DB_PASSWORD"):
        base_de_datos.url_base_de_datos()


def test_las_migraciones_usan_el_mismo_dsn_con_su_propio_usuario_por_defecto(monkeypatch):
    """DT-80: `migraciones/env.py` ya no arma la URL por su cuenta; el usuario de migraciones es solo otro valor por defecto."""
    monkeypatch.setattr(base_de_datos, "HOST_POR_DEFECTO", "postgres-x")
    monkeypatch.setattr(base_de_datos, "NOMBRE_POR_DEFECTO", "x")
    monkeypatch.delenv("DB_USER", raising=False)
    monkeypatch.setenv("DB_PASSWORD", "secreto")
    assert base_de_datos.url_base_de_datos(usuario_por_defecto="migraciones_x") == "postgresql+psycopg://migraciones_x:secreto@postgres-x:5432/x"


def test_db_user_del_entorno_manda_sobre_cualquier_usuario_por_defecto(monkeypatch):
    monkeypatch.setenv("DB_USER", "desde_entorno")
    monkeypatch.setenv("DB_PASSWORD", "secreto")
    assert "//desde_entorno:" in base_de_datos.url_base_de_datos(usuario_por_defecto="migraciones_x")
