"""Módulo profundo: una sola operación de búsqueda sobre la base `conocimiento` (ADR 0044).

Nunca se consulta sin PYME, marca, modelo y `aprobado`. Las consultas son SQL parametrizadas:
el texto y el vector vienen como parámetros, nunca concatenados.
"""
from django.db import connections

COLUMNAS = """f.id AS fragmento_id, f.documento_id, f.pagina, f.texto,
              d.fuente, d.url, d.fecha_verificacion::text AS fecha_verificacion,
              f.hash_contenido, f.aprobado"""
ORIGEN = """FROM conocimiento.fragmento_de_conocimiento f
            JOIN conocimiento.documento_de_conocimiento d ON d.id = f.documento_id"""


def buscar(*, pyme_id: int, marca: str, modelo: str, consulta: str,
           embedding: list[float] | None = None, top_k: int = 5) -> list[dict]:
    tope = max(1, min(int(top_k), 10))
    if embedding:
        vector = "[" + ",".join(f"{float(x):.6f}" for x in embedding[:1024]) + "]"
        sql = (f"SELECT {COLUMNAS} {ORIGEN} "
               "WHERE f.pyme_id=%s AND f.marca=%s AND f.modelo=%s AND f.aprobado AND d.aprobado "
               "ORDER BY f.embedding <=> %s::vector LIMIT %s")
        parametros = [pyme_id, marca, modelo, vector, tope]
    else:
        sql = (f"SELECT {COLUMNAS} {ORIGEN} "
               "WHERE f.pyme_id=%s AND f.marca=%s AND f.modelo=%s AND f.aprobado AND d.aprobado "
               "AND to_tsvector('spanish', f.texto) @@ plainto_tsquery('spanish', %s) "
               "ORDER BY ts_rank(to_tsvector('spanish', f.texto), plainto_tsquery('spanish', %s)) DESC LIMIT %s")
        parametros = [pyme_id, marca, modelo, consulta, consulta, tope]

    with connections["conocimiento"].cursor() as cursor:
        cursor.execute(sql, parametros)
        columnas = [c[0] for c in cursor.description]
        return [dict(zip(columnas, fila)) for fila in cursor.fetchall()]
