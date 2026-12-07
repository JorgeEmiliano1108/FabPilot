"""S2 · Los fragmentos conservan la página real del PDF, no la del encabezado aproximado."""
import pytest
from django.db import connections

from aplicaciones.conocimiento import repositorio

MARKDOWN = """<!-- pagina: 1 -->
Cambiar aceite cada 500 horas de operación.

<!-- pagina: 14 -->
Revisar el filtro cada 6 meses.

<!-- pagina: 20 -->
Apretar los pernos del husillo.
"""


@pytest.fixture(autouse=True)
def tablas_de_conocimiento(db, monkeypatch):
    monkeypatch.setattr(repositorio, "ALIAS", "default")
    with connections["default"].cursor() as cursor:
        cursor.execute("CREATE SCHEMA IF NOT EXISTS conocimiento")
        cursor.execute("""CREATE TABLE IF NOT EXISTS conocimiento.documento_de_conocimiento (
            id bigserial PRIMARY KEY, pyme_id integer NOT NULL, marca text NOT NULL DEFAULT '', modelo text NOT NULL DEFAULT '',
            fuente text NOT NULL DEFAULT '', url text NOT NULL DEFAULT '', fecha_verificacion date,
            hash_contenido text NOT NULL DEFAULT '', markdown text NOT NULL DEFAULT '', aprobado boolean NOT NULL DEFAULT false,
            activo boolean NOT NULL DEFAULT true)""")
        cursor.execute("""CREATE TABLE IF NOT EXISTS conocimiento.fragmento_de_conocimiento (
            id bigserial PRIMARY KEY, pyme_id integer NOT NULL, documento_id integer NOT NULL,
            marca text NOT NULL DEFAULT '', modelo text NOT NULL DEFAULT '', pagina integer NOT NULL DEFAULT 0,
            texto text NOT NULL, embedding text, hash_contenido text NOT NULL DEFAULT '', aprobado boolean NOT NULL DEFAULT false)""")
        cursor.execute("DELETE FROM conocimiento.fragmento_de_conocimiento")
        cursor.execute("DELETE FROM conocimiento.documento_de_conocimiento")


def test_la_busqueda_cita_la_pagina_del_marcador(pyme_a):
    documento_id = repositorio.crear_documento(
        pyme_id=pyme_a.pk, marca="Haas", modelo="VF-2", fuente="Manual VF-2",
        url="https://ejemplo.mx/vf2.pdf", hash_contenido="s2", markdown=MARKDOWN,
    )
    repositorio.indexar(pyme_id=pyme_a.pk, documento_id=documento_id, marca="Haas", modelo="VF-2",
                        hash_contenido="s2", markdown=MARKDOWN)
    repositorio.aprobar(pyme_id=pyme_a.pk, documento_id=documento_id)

    filtro = repositorio.buscar(pyme_id=pyme_a.pk, marca="Haas", modelo="VF-2", consulta="filtro")
    aceite = repositorio.buscar(pyme_id=pyme_a.pk, marca="Haas", modelo="VF-2", consulta="aceite")

    assert len(filtro) == 1 and filtro[0]["pagina"] == 14
    assert len(aceite) == 1 and aceite[0]["pagina"] == 1


def test_el_formato_antiguo_con_p_en_el_encabezado_sigue_funcionando(pyme_a):
    markdown = "# Manual p.9\n\nCambiar aceite cada 500 horas.\n"
    documento_id = repositorio.crear_documento(
        pyme_id=pyme_a.pk, marca="Haas", modelo="VF-2", fuente="Manual",
        url="https://ejemplo.mx/legacy", hash_contenido="s2-legacy", markdown=markdown,
    )
    repositorio.indexar(pyme_id=pyme_a.pk, documento_id=documento_id, marca="Haas", modelo="VF-2",
                        hash_contenido="s2-legacy", markdown=markdown)
    repositorio.aprobar(pyme_id=pyme_a.pk, documento_id=documento_id)

    encontrados = repositorio.buscar(pyme_id=pyme_a.pk, marca="Haas", modelo="VF-2", consulta="aceite")
    assert len(encontrados) == 1 and encontrados[0]["pagina"] == 9
