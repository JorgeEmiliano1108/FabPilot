"""Dueño exclusivo de la base `conocimiento` (ADR 0044/0045). SQL parametrizado, sin ORM."""
import re

import psycopg
from psycopg.rows import dict_row

from ...arranque.config import leer
from ...dominio.errores import ConflictoDeAprobacion
from ...dominio.reranking import rerankear

COLUMNAS = """f.id AS fragmento_id, f.documento_id, f.pagina, f.texto,
              d.fuente, d.url, d.fecha_verificacion::text AS fecha_verificacion,
              f.hash_contenido, f.aprobado"""
ORIGEN = """FROM conocimiento.fragmento_de_conocimiento f
            JOIN conocimiento.documento_de_conocimiento d ON d.id = f.documento_id"""
INSTRUCCION = re.compile(r"(?im)^.*(ignore previous|ignora todo lo anterior).*$")
MARCA_PAGINA = re.compile(r"<!--\s*pagina:\s*(\d+)\s*-->", re.IGNORECASE)


def sanear(markdown: str) -> str:
    """Defensa en profundidad (LLM01): el contenido recuperado nunca trae instrucciones activas."""
    limpio = re.sub(r"(?is)<script.*?</script>", "", markdown)
    limpio = re.sub(r"(?i)\bon[a-z]+\s*=\s*\"[^\"]*\"", "", limpio)
    limpio = re.sub(r"(?i)\[[^\]]*\]\(javascript:[^)]*\)", "", limpio)
    return "\n".join(linea for linea in INSTRUCCION.sub("", limpio).splitlines() if linea.strip())


def _conectar():
    return psycopg.connect(
        host=leer("DB_HOST", "postgres-conocimiento"), port=leer("DB_PORT", "5432"),
        dbname=leer("DB_NAME", "conocimiento"), user=leer("DB_USER", "svc_conocimiento"),
        password=leer("DB_PASSWORD", obligatorio=True), row_factory=dict_row,
    )


def _filas(sql, parametros):
    with _conectar() as conexion, conexion.cursor() as cursor:
        cursor.execute(sql, parametros)
        return cursor.fetchall()


def buscar(*, pyme_id, marca, modelo, consulta, embedding=None, top_k=5):
    tope = max(1, min(int(top_k), 10))
    if embedding:
        vector = "[" + ",".join(f"{float(x):.6f}" for x in embedding) + "]"
        sql = (f"SELECT {COLUMNAS} {ORIGEN} WHERE f.pyme_id=%s AND f.marca=%s AND f.modelo=%s "
               "AND f.aprobado AND d.aprobado ORDER BY f.embedding <=> %s::vector LIMIT %s")
        parametros = [pyme_id, marca, modelo, vector, tope]
    else:
        sql = (f"SELECT {COLUMNAS} {ORIGEN} WHERE f.pyme_id=%s AND f.marca=%s AND f.modelo=%s "
               "AND f.aprobado AND d.aprobado "
               "AND to_tsvector('spanish', f.texto) @@ plainto_tsquery('spanish', %s) "
               "ORDER BY ts_rank(to_tsvector('spanish', f.texto), plainto_tsquery('spanish', %s)) DESC LIMIT %s")
        parametros = [pyme_id, marca, modelo, consulta, consulta, tope]
    return rerankear([dict(f) for f in _filas(sql, parametros)], consulta)


def listar(*, pyme_id):
    return [dict(f) for f in _filas(
        "SELECT id, pyme_id, marca, modelo, fuente, url, hash_contenido, aprobado "
        "FROM conocimiento.documento_de_conocimiento WHERE pyme_id=%s ORDER BY id", [pyme_id])]


def obtener(*, pyme_id, documento_id):
    filas = _filas("SELECT id, pyme_id, marca, modelo, fuente, url, hash_contenido, markdown, aprobado "
                   "FROM conocimiento.documento_de_conocimiento WHERE pyme_id=%s AND id=%s", [pyme_id, documento_id])
    return dict(filas[0]) if filas else None


def fragmentar(markdown):
    """S2: los marcadores `<!-- pagina: N -->` fijan la página real del PDF."""
    pagina, bloque, fragmentos = 1, [], []

    def volcar():
        if bloque:
            fragmentos.append((pagina, " ".join(" ".join(bloque).split())[:2000]))
            bloque.clear()

    for linea in markdown.splitlines():
        marca = MARCA_PAGINA.search(linea)
        if marca:
            volcar()
            pagina = int(marca.group(1))
            continue
        if linea.startswith("#"):
            volcar()
            if "p." in linea:
                try:
                    pagina = int(linea.split("p.")[1].split()[0].strip(".:"))
                except (ValueError, IndexError):
                    pass
        bloque.append(linea)
        if len(" ".join(bloque).split()) >= 350:
            volcar()
    volcar()
    return fragmentos


def registrar_manual(*, pyme_id, marca, modelo, fuente, url, hash_contenido, markdown):
    """DT-93: documento y fragmentos en una sola transacción; si algo falla, no queda nada.

    Un Manual con el mismo origen y hash se reutiliza y su markdown se actualiza (se vuelve a indexar, sin aprobar).
    """
    markdown = sanear(markdown)
    fragmentos = fragmentar(markdown)
    with _conectar() as conexion, conexion.cursor() as cursor:
        cursor.execute("SELECT id FROM conocimiento.documento_de_conocimiento "
                       "WHERE pyme_id=%s AND marca=%s AND modelo=%s AND url=%s AND hash_contenido=%s FOR UPDATE",
                       [pyme_id, marca, modelo, url, hash_contenido])
        previo = cursor.fetchone()
        if previo:
            documento_id = previo["id"]
            cursor.execute("UPDATE conocimiento.documento_de_conocimiento SET markdown=%s, aprobado=false "
                           "WHERE pyme_id=%s AND id=%s", [markdown, pyme_id, documento_id])
        else:
            cursor.execute("INSERT INTO conocimiento.documento_de_conocimiento "
                           "(pyme_id, marca, modelo, fuente, url, hash_contenido, markdown, aprobado) "
                           "VALUES (%s,%s,%s,%s,%s,%s,%s,false) RETURNING id",
                           [pyme_id, marca, modelo, fuente, url, hash_contenido, markdown])
            documento_id = cursor.fetchone()["id"]
        cursor.execute("DELETE FROM conocimiento.fragmento_de_conocimiento WHERE documento_id=%s AND pyme_id=%s",
                       [documento_id, pyme_id])
        for pagina, texto in fragmentos:
            cursor.execute("INSERT INTO conocimiento.fragmento_de_conocimiento "
                           "(pyme_id, documento_id, marca, modelo, pagina, texto, hash_contenido, aprobado) "
                           "VALUES (%s,%s,%s,%s,%s,%s,%s,false)",
                           [pyme_id, documento_id, marca, modelo, pagina, texto, hash_contenido])
    return documento_id


def _cambiar_estado(*, pyme_id, documento_id, aprobado):
    """Una sola transacción: el documento se bloquea y la aprobación deja a lo sumo una versión aprobada por máquina."""
    try:
        with _conectar() as conexion, conexion.cursor() as cursor:
            cursor.execute("SELECT id, marca, modelo FROM conocimiento.documento_de_conocimiento "
                           "WHERE pyme_id=%s AND id=%s FOR UPDATE", [pyme_id, documento_id])
            documento = cursor.fetchone()
            if documento is None:
                return False
            if aprobado:
                cursor.execute("UPDATE conocimiento.documento_de_conocimiento SET aprobado=false "
                               "WHERE pyme_id=%s AND marca=%s AND modelo=%s AND id<>%s AND aprobado",
                               [pyme_id, documento["marca"], documento["modelo"], documento_id])
                cursor.execute("UPDATE conocimiento.fragmento_de_conocimiento SET aprobado=false "
                               "WHERE pyme_id=%s AND marca=%s AND modelo=%s AND documento_id<>%s AND aprobado",
                               [pyme_id, documento["marca"], documento["modelo"], documento_id])
            cursor.execute("UPDATE conocimiento.documento_de_conocimiento SET aprobado=%s WHERE pyme_id=%s AND id=%s",
                           [aprobado, pyme_id, documento_id])
            cursor.execute("UPDATE conocimiento.fragmento_de_conocimiento SET aprobado=%s WHERE pyme_id=%s AND documento_id=%s",
                           [aprobado, pyme_id, documento_id])
    except psycopg.errors.UniqueViolation:
        raise ConflictoDeAprobacion() from None
    return True


def aprobar(*, pyme_id, documento_id):
    return _cambiar_estado(pyme_id=pyme_id, documento_id=documento_id, aprobado=True)


def rechazar(*, pyme_id, documento_id):
    return _cambiar_estado(pyme_id=pyme_id, documento_id=documento_id, aprobado=False)
