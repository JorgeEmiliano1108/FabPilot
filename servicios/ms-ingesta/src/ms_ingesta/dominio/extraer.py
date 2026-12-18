"""Extracción pura de HTML a Markdown con procedencia (ADR 0050).

El contenido web es dato no confiable: se descartan etiquetas, atributos y frases
de instrucción antes de devolverlo. Los marcadores de página son estables para
que S2 pueda citar `M-<documento>#p<n>`.
"""
import hashlib
import re
from typing import Any
from html.parser import HTMLParser
from io import BytesIO
from urllib.parse import urlparse

from pypdf import PdfReader

from .errores import ContenidoNoUtilizable, FuenteNoPermitida
from .kdd import tareas_de_mantenimiento
from .saneo import sanear, sanear_texto

MAX_CARACTERES = 2_000_000
MAX_PAGINAS = 200


def validar_url(url: str, permitidos: set[str]) -> None:
    try:
        partes = urlparse(url)
        # `hostname` y `port` validan al accederse: ':abc' o corchetes mal formados lanzan ValueError.
        hostname, puerto = partes.hostname, partes.port
    except ValueError:
        raise FuenteNoPermitida("url_invalida") from None
    if partes.scheme != "https" or partes.username or partes.password:
        raise FuenteNoPermitida("esquema_o_credenciales_no_permitidos")
    if (hostname or "").lower() not in {h.lower() for h in permitidos}:
        raise FuenteNoPermitida("host_no_permitido")
    if puerto not in (None, 443) or partes.query or partes.fragment:
        raise FuenteNoPermitida("destino_no_permitido")


class _Lector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.omitir = 0
        self.titulo = ""
        self._en_titulo = False
        self._encabezado = False
        self.partes: list[str] = []

    def handle_starttag(self, etiqueta: str, attrs: list[tuple[str, str | None]]) -> None:
        if etiqueta in {"script", "style", "noscript", "iframe", "form"}:
            self.omitir += 1
        if etiqueta == "title":
            self._en_titulo = True
        if self.omitir:
            return
        if re.fullmatch(r"h[1-6]", etiqueta) or etiqueta in {"p", "div", "li", "tr", "br", "section", "table"}:
            self.partes.append("\n")
        if re.fullmatch(r"h[1-6]", etiqueta):
            self._encabezado = True

    def handle_endtag(self, etiqueta: str) -> None:
        if etiqueta in {"script", "style", "noscript", "iframe", "form"} and self.omitir:
            self.omitir -= 1
        if etiqueta == "title":
            self._en_titulo = False
        if self.omitir:
            return
        if re.fullmatch(r"h[1-6]", etiqueta) or etiqueta in {"p", "div", "li", "tr", "section", "table"}:
            self.partes.append("\n")

    def handle_data(self, dato: str) -> None:
        if self.omitir:
            return
        texto = " ".join(dato.split())
        if not texto:
            return
        if self._en_titulo:
            self.titulo = (self.titulo + " " + texto).strip()[:120]
        prefijo = "# " if self._encabezado else ""
        self.partes.append(prefijo + texto)
        self._encabezado = False


def html_a_markdown(html: str) -> tuple[str, str]:
    if len(html) > MAX_CARACTERES:
        raise ContenidoNoUtilizable("demasiado_grande")
    lector = _Lector()
    lector.feed(html)
    lineas = [linea.strip() for linea in "".join(lector.partes).splitlines()]
    limpias: list[str] = []
    en_blanco = False
    for linea in lineas:
        if not linea:
            if not en_blanco and limpias:
                limpias.append("")
            en_blanco = True
            continue
        en_blanco = False
        limpias.append(linea)
    texto = sanear("\n".join(limpias)).strip()
    if len(texto) < 40:
        raise ContenidoNoUtilizable("sin_texto")
    pagina, con_marcas = 0, []
    for linea in texto.splitlines():
        if linea.startswith("#"):
            pagina += 1
            con_marcas.append(f"<!-- pagina: {pagina} -->")
        con_marcas.append(linea)
    if pagina == 0:
        con_marcas.insert(0, "<!-- pagina: 1 -->")
        pagina = 1
    return "\n".join(con_marcas).strip(), lector.titulo


def pdf_a_markdown(datos: bytes) -> tuple[str, str, list[str]]:
    """PDF con capa de texto: una página real por marcador, sin OCR."""
    try:
        lector = PdfReader(BytesIO(datos))
        paginas = lector.pages
        if len(paginas) > MAX_PAGINAS:
            raise ContenidoNoUtilizable("demasiadas_paginas")
        bloques, avisos = [], []
        for numero, pagina in enumerate(paginas, 1):
            texto = sanear_texto(pagina.extract_text() or "")
            if not texto:
                avisos.append(f"sin_texto_pagina_{numero}")
                continue
            bloques.append(f"<!-- pagina: {numero} -->\n{texto}")
    except ContenidoNoUtilizable:
        raise
    except Exception:
        raise ContenidoNoUtilizable("pdf_invalido") from None
    if not bloques:
        raise ContenidoNoUtilizable("sin_texto")
    titulo = ""
    if lector.metadata and lector.metadata.title:
        titulo = str(lector.metadata.title)[:120]
    return "\n\n".join(bloques), titulo, avisos


def extraer(datos: bytes, tipo: str, url: str, marca: str, modelo: str) -> dict[str, Any]:
    # La URL ya la validó el descargador contra la allowlist antes de traer los bytes (DT-96);
    # esta función es pura y no finge validar contra su propio hostname.
    es_pdf = tipo == "application/pdf" or datos[:4] == b"%PDF"
    if es_pdf:
        markdown, titulo, avisos = pdf_a_markdown(datos)
        tipo_real = "pdf"
    else:
        texto = datos.decode("utf-8", errors="replace")
        if tipo == "text/markdown" or "<!-- pagina:" in texto:
            markdown, titulo, tipo_real = sanear(texto).strip(), "", "markdown"
        else:
            markdown, titulo = html_a_markdown(texto)
            tipo_real = "html"
        avisos = []
    return {
        "markdown": markdown,
        "fuente": titulo or urlparse(url).hostname or "",
        "url": url,
        "hash_contenido": hashlib.sha256(markdown.encode()).hexdigest()[:32],
        "paginas": markdown.count("<!-- pagina:"),
        "advertencias": avisos,
        "tareas_extraidas": tareas_de_mantenimiento(markdown),
        "metadatos": {"tipo": tipo_real, "marca": marca, "modelo": modelo},
    }
