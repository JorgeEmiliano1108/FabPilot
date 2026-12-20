"""C-10 · El fragmentador respeta los marcadores de página producidos por C-11."""
import psycopg
import pytest

from ms_conocimiento.adaptadores.salida import repositorio
from ms_conocimiento.dominio.errores import ConflictoDeAprobacion


def test_marcadores_de_pagina_guian_los_fragmentos():
    markdown = """<!-- pagina: 1 -->
Cambiar aceite cada 500 horas.

<!-- pagina: 14 -->
Revisar el filtro cada 6 meses.
"""
    fragmentos = repositorio.fragmentar(markdown)
    assert [pagina for pagina, _ in fragmentos] == [1, 14]
    assert "Cambiar aceite" in fragmentos[0][1]
    assert "filtro" in fragmentos[1][1]


def test_encabezado_antiguo_con_p_tambien_fija_la_pagina():
    fragmentos = repositorio.fragmentar("# Manual p.7\n\nCambiar aceite cada 500 horas.\n")
    assert [pagina for pagina, _ in fragmentos] == [7]


class ConexionFalsa:
    """Doble de psycopg: cuenta conexiones y registra sentencias; `falla_en` simula un error de la base."""
    abiertas = 0

    def __init__(self, previo=None, falla_en=None):
        self.sentencias, self.previo, self.falla_en = [], previo, falla_en
        self.confirmada = self.revertida = False

    def __call__(self, *a, **k):
        ConexionFalsa.abiertas += 1
        return self

    def __enter__(self):
        return self

    def __exit__(self, tipo, *_):
        self.confirmada, self.revertida = tipo is None, tipo is not None
        return False

    def cursor(self):
        return self

    def execute(self, sql, parametros=None):
        self.sentencias.append(" ".join(sql.split()))
        if self.falla_en and self.falla_en in sql:
            raise RuntimeError("falla simulada")

    def fetchone(self):
        return self.previo if self.sentencias[-1].startswith("SELECT id") else {"id": 7}


def _registrar(monkeypatch, conexion, markdown="Cambiar aceite cada 500 horas."):
    ConexionFalsa.abiertas = 0
    monkeypatch.setattr(repositorio, "_conectar", conexion)
    return repositorio.registrar_manual(pyme_id=1, marca="Haas", modelo="VF-2", fuente="Manual", url="https://e.mx/m.pdf",
                                        hash_contenido="h", markdown=markdown)


def test_registrar_manual_crea_e_indexa_en_una_sola_transaccion(monkeypatch):
    """DT-93: documento y fragmentos nacen juntos o no nacen."""
    conexion = ConexionFalsa()
    assert _registrar(monkeypatch, conexion) == 7
    assert ConexionFalsa.abiertas == 1 and conexion.confirmada
    assert any(s.startswith("INSERT INTO conocimiento.documento_de_conocimiento") for s in conexion.sentencias)
    assert any(s.startswith("INSERT INTO conocimiento.fragmento_de_conocimiento") for s in conexion.sentencias)


def test_si_falla_el_indice_el_documento_no_queda(monkeypatch):
    conexion = ConexionFalsa(falla_en="INSERT INTO conocimiento.fragmento_de_conocimiento")
    with pytest.raises(RuntimeError):
        _registrar(monkeypatch, conexion)
    assert conexion.revertida and not conexion.confirmada


def test_reutilizar_un_documento_actualiza_su_markdown(monkeypatch):
    conexion = ConexionFalsa(previo={"id": 3})
    assert _registrar(monkeypatch, conexion, markdown="Texto nuevo.") == 3
    assert any(s.startswith("UPDATE conocimiento.documento_de_conocimiento SET markdown") for s in conexion.sentencias)


def test_aprobar_bloquea_el_documento_y_actua_en_una_sola_transaccion(monkeypatch):
    conexion = ConexionFalsa(previo={"id": 3, "marca": "Haas", "modelo": "VF-2"})
    conexion.fetchone = lambda: {"id": 3, "marca": "Haas", "modelo": "VF-2"}
    ConexionFalsa.abiertas = 0
    monkeypatch.setattr(repositorio, "_conectar", conexion)
    assert repositorio.aprobar(pyme_id=1, documento_id=3) is True
    assert ConexionFalsa.abiertas == 1
    assert any("FOR UPDATE" in s for s in conexion.sentencias)


def test_dos_aprobaciones_de_documentos_distintos_dejan_un_conflicto_y_no_un_error_de_base(monkeypatch):
    """DT-93: el índice único parcial frena la segunda; el repositorio lo expresa como `ConflictoDeAprobacion` y la transacción se revierte."""
    class Choque(ConexionFalsa):
        def execute(self, sql, parametros=None):
            super().execute(sql, parametros)
            if sql.lstrip().startswith("UPDATE conocimiento.documento_de_conocimiento SET aprobado=%s"):
                raise psycopg.errors.UniqueViolation("documento_una_aprobada_idx")
    conexion = Choque(previo={"id": 3, "marca": "Haas", "modelo": "VF-2"})
    monkeypatch.setattr(repositorio, "_conectar", conexion)
    with pytest.raises(ConflictoDeAprobacion):
        repositorio.aprobar(pyme_id=1, documento_id=3)
    assert conexion.revertida
