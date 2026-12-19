"""DT-113: la base real puede divergir de las migraciones (columnas heredadas NOT NULL daban 500 al insertar)."""
import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection


def correr(capsys):
    try:
        call_command("verificar_esquema")
        return None, capsys.readouterr().out
    except CommandError as e:
        return str(e), capsys.readouterr().out


@pytest.mark.django_db
def test_una_base_migrada_coincide_con_los_modelos(capsys):
    error, salida = correr(capsys)
    assert error is None, error
    assert "esquema: todo en orden" in salida


@pytest.mark.django_db
def test_una_columna_not_null_sin_default_que_ningun_modelo_conoce_se_detecta(capsys):
    with connection.cursor() as c:
        c.execute("alter table alertas_alerta add column creado_por_tipo_heredado varchar(20) not null default 'x'")
        c.execute("alter table alertas_alerta alter column creado_por_tipo_heredado drop default")
    error, _ = correr(capsys)  # el DDL de PostgreSQL es transaccional: la prueba lo revierte sola
    assert error and "alertas_alerta.creado_por_tipo_heredado" in error and "NOT NULL" in error


@pytest.mark.django_db
def test_una_columna_que_el_modelo_espera_y_la_base_no_tiene_se_detecta(capsys):
    with connection.cursor() as c:
        c.execute("alter table alertas_alerta rename column umbral to umbral_perdido")
    error, _ = correr(capsys)
    assert error and "alertas_alerta.umbral" in error and "falta" in error
