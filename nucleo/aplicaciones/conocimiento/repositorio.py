"""Módulo profundo: búsqueda y ciclo de aprobación del conocimiento (ADR 0044/0045).

Toda consulta lleva PYME, marca, modelo y `aprobado`. El texto y el vector van como
parámetros, nunca concatenados. `ALIAS` se sustituye en pruebas para reflejar la
conexión por defecto sin contactar al contenedor de pgvector.
"""
import json
import re
import time
import urllib.request
import uuid
import jwt
from cryptography.hazmat.primitives import serialization
from django.db import connections, transaction
from nucleo_comun.entorno import leer
from nucleo_comun.tls_interno import contexto_tls_interno

ALIAS = "conocimiento"
_URL = leer("URL_CONOCIMIENTO", "")  # si está definida, C-03 habla con ms-conocimiento (extracción de C-10)


def _por_http() -> bool:
    return bool(_URL)


def _token(pyme_id: int, alcance: str) -> str:
    pem = leer("JWT_SA_02_PRIVADA", obligatorio=True)
    clave = serialization.load_pem_private_key(pem.encode(), password=None)
    ahora = int(time.time())
    return jwt.encode({"sub": "SA-02", "scope": alcance, "pyme": pyme_id, "iat": ahora, "exp": ahora + 300,
                       "aud": "ms-conocimiento", "iss": "nucleo", "jti": uuid.uuid4().hex},
                      clave, algorithm="EdDSA", headers={"kid": "SA-02"})


def _llamar(metodo: str, ruta: str, pyme_id: int, alcance: str, cuerpo: dict | None = None):
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    peticion = urllib.request.Request(
        _URL.rstrip("/") + ruta, data=datos, method=metodo,
        headers={"Authorization": f"Bearer {_token(pyme_id, alcance)}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(peticion, timeout=5.0, context=contexto_tls_interno()) as respuesta:
        contenido = respuesta.read()
        return json.loads(contenido) if contenido else None
COLUMNAS = """f.id AS fragmento_id, f.documento_id, f.pagina, f.texto,
              d.fuente, d.url, d.fecha_verificacion::text AS fecha_verificacion,
              f.hash_contenido, f.aprobado"""
ORIGEN = """FROM conocimiento.fragmento_de_conocimiento f
            JOIN conocimiento.documento_de_conocimiento d ON d.id = f.documento_id"""


def _filas(sql: str, parametros: list) -> list[dict]:
    with connections[ALIAS].cursor() as cursor:
        cursor.execute(sql, parametros)
        columnas = [c[0] for c in cursor.description]
        return [dict(zip(columnas, fila)) for fila in cursor.fetchall()]


def buscar(*, pyme_id: int, marca: str, modelo: str, consulta: str,
           embedding: list[float] | None = None, top_k: int = 5) -> list[dict]:
    if _por_http():
        return _llamar("POST", "/v1/buscar", pyme_id, "conocimiento:leer",
                       {"marca": marca, "modelo": modelo, "consulta": consulta, "embedding": embedding, "top_k": top_k})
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
    return _filas(sql, parametros)


def listar(*, pyme_id: int) -> list[dict]:
    if _por_http():
        return _llamar("GET", "/v1/manuales", pyme_id, "conocimiento:leer")
    return _filas("SELECT id, pyme_id, marca, modelo, fuente, url, hash_contenido, aprobado "
                  "FROM conocimiento.documento_de_conocimiento WHERE pyme_id=%s ORDER BY id", [pyme_id])


def obtener(*, pyme_id: int, documento_id: int) -> dict | None:
    if _por_http():
        return _llamar("GET", f"/v1/manuales/{documento_id}", pyme_id, "conocimiento:leer")
    filas = _filas("SELECT id, pyme_id, marca, modelo, fuente, url, hash_contenido, markdown, aprobado "
                   "FROM conocimiento.documento_de_conocimiento WHERE pyme_id=%s AND id=%s",
                   [pyme_id, documento_id])
    return filas[0] if filas else None


def crear_documento(*, pyme_id: int, marca: str, modelo: str, fuente: str, url: str,
                    hash_contenido: str, markdown: str) -> int:
    """Mismo hash → misma versión; hash distinto → versión nueva pendiente de aprobación."""
    if _por_http():
        return _llamar("POST", "/v1/manuales", pyme_id, "conocimiento:editar",
                       {"pyme_id": pyme_id, "marca": marca, "modelo": modelo, "fuente": fuente, "url": url,
                        "hash_contenido": hash_contenido, "markdown": markdown})["id"]
    with connections[ALIAS].cursor() as cursor:
        cursor.execute("SELECT id FROM conocimiento.documento_de_conocimiento "
                       "WHERE pyme_id=%s AND marca=%s AND modelo=%s AND url=%s AND hash_contenido=%s",
                       [pyme_id, marca, modelo, url, hash_contenido])
        previo = cursor.fetchone()
        if previo:
            return previo[0]
        cursor.execute("INSERT INTO conocimiento.documento_de_conocimiento "
                       "(pyme_id, marca, modelo, fuente, url, hash_contenido, markdown, aprobado) "
                       "VALUES (%s,%s,%s,%s,%s,%s,%s,false) RETURNING id",
                       [pyme_id, marca, modelo, fuente, url, hash_contenido, markdown])
        return cursor.fetchone()[0]


MARCA_PAGINA = re.compile(r"<!--\s*pagina:\s*(\d+)\s*-->", re.IGNORECASE)


def fragmentar(markdown: str) -> list[tuple[int, str]]:
    """Corta por marcador de página, encabezado y ~350 palabras (S2, ADR 0050)."""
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


def indexar(*, pyme_id: int, documento_id: int, marca: str, modelo: str, hash_contenido: str,
            markdown: str) -> int:
    if _por_http():
        return 0  # ms-conocimiento ya indexó al crear el documento
    fragmentos = fragmentar(markdown)
    with connections[ALIAS].cursor() as cursor:
        cursor.execute("DELETE FROM conocimiento.fragmento_de_conocimiento WHERE documento_id=%s AND pyme_id=%s",
                       [documento_id, pyme_id])
        for pagina, texto in fragmentos:
            cursor.execute("INSERT INTO conocimiento.fragmento_de_conocimiento "
                           "(pyme_id, documento_id, marca, modelo, pagina, texto, hash_contenido, aprobado) "
                           "VALUES (%s,%s,%s,%s,%s,%s,%s,false)",
                           [pyme_id, documento_id, marca, modelo, pagina, texto, hash_contenido])
    return len(fragmentos)


def aprobar(*, pyme_id: int, documento_id: int) -> bool:
    if _por_http():
        _llamar("POST", f"/v1/manuales/{documento_id}/aprobar", pyme_id, "conocimiento:editar", {"pyme_id": pyme_id})
        return True
    documento = obtener(pyme_id=pyme_id, documento_id=documento_id)
    if documento is None:
        return False
    with transaction.atomic(using=ALIAS), connections[ALIAS].cursor() as cursor:
        # Solo una versión aprobada por marca y modelo: desindexa la anterior.
        cursor.execute("UPDATE conocimiento.documento_de_conocimiento SET aprobado=false "
                       "WHERE pyme_id=%s AND marca=%s AND modelo=%s AND id<>%s AND aprobado",
                       [pyme_id, documento["marca"], documento["modelo"], documento_id])
        cursor.execute("UPDATE conocimiento.fragmento_de_conocimiento SET aprobado=false "
                       "WHERE pyme_id=%s AND marca=%s AND modelo=%s AND documento_id<>%s AND aprobado",
                       [pyme_id, documento["marca"], documento["modelo"], documento_id])
        cursor.execute("UPDATE conocimiento.documento_de_conocimiento SET aprobado=true WHERE pyme_id=%s AND id=%s",
                       [pyme_id, documento_id])
        cursor.execute("UPDATE conocimiento.fragmento_de_conocimiento SET aprobado=true WHERE pyme_id=%s AND documento_id=%s",
                       [pyme_id, documento_id])
    return True


def rechazar(*, pyme_id: int, documento_id: int) -> bool:
    if _por_http():
        _llamar("POST", f"/v1/manuales/{documento_id}/rechazar", pyme_id, "conocimiento:editar", {"pyme_id": pyme_id})
        return True
    if obtener(pyme_id=pyme_id, documento_id=documento_id) is None:
        return False
    with connections[ALIAS].cursor() as cursor:
        cursor.execute("UPDATE conocimiento.documento_de_conocimiento SET aprobado=false WHERE pyme_id=%s AND id=%s",
                       [pyme_id, documento_id])
        cursor.execute("UPDATE conocimiento.fragmento_de_conocimiento SET aprobado=false WHERE pyme_id=%s AND documento_id=%s",
                       [pyme_id, documento_id])
    return True
