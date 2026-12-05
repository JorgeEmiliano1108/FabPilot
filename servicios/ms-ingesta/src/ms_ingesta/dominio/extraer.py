"""Extracción pura de HTML a Markdown con procedencia (ADR 0050).

El contenido web es dato no confiable: se descartan etiquetas, atributos y frases
de instrucción antes de devolverlo. Los marcadores de página son estables para
que S2 pueda citar `M-<documento>#p<n>`.
"""
import hashlib
import re
from html.parser import HTMLParser
from urllib.parse import urlparse

from .errores import ContenidoNoUtilizable, FuenteNoPermitida

INSTRUCCION = re.compile(r"(?im)^.*(ignore previous|ignora todo lo anterior|system:).*$")
MAX_CARACTERES = 2_000_000


def validar_url(url: str, permitidos: set[str]) -> None:
    try:
        partes = urlparse(url)
    except ValueError:
        raise FuenteNoPermitida("url_invalida") from None
    if partes.scheme != "https" or partes.username or partes.password:
        raise FuenteNoPermitida("esquema_o_credenciales_no_permitidos")
    if (partes.hostname or "").lower() not in {h.lower() for h in permitidos}:
        raise FuenteNoPermitida("host_no_permitido")
    if partes.port not in (None, 443) or partes.query or partes.fragment:
        raise FuenteNoPermitida("destino_no_permitido")


class _Lector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.omitir = 0
        self.titulo = ""
        self._en_titulo = False
        self._encabezado = False
        self.partes: list[str] = []

    def handle_starttag(self, etiqueta, attrs):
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

    def handle_endtag(self, etiqueta):
        if etiqueta in {"script", "style", "noscript", "iframe", "form"} and self.omitir:
            self.omitir -= 1
        if etiqueta == "title":
            self._en_titulo = False
        if self.omitir:
            return
        if re.fullmatch(r"h[1-6]", etiqueta) or etiqueta in {"p", "div", "li", "tr", "section", "table"}:
            self.partes.append("\n")

    def handle_data(self, dato):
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


def sanear(texto: str) -> str:
    limpio = re.sub(r"(?is)<script.*?</script>", "", texto)
    limpio = re.sub(r"(?i)\bon[a-z]+\s*=\s*\"[^\"]*\"", "", limpio)
    limpio = re.sub(r"(?i)\[[^\]]*\]\(javascript:[^)]*\)", "", limpio)
    limpio = re.sub(r"(?i)javascript:[^\s)\]]+", "", limpio)
    return "\n".join(linea for linea in INSTRUCCION.sub("", limpio).splitlines() if linea.strip())


def html_a_markdown(html: str) -> tuple[str, str]:
    if len(html) > MAX_CARACTERES:
        raise ContenidoNoUtilizable("demasiado_grande")
    lector = _Lector()
    lector.feed(html)
    lineas = [linea.strip() for linea in "".join(lector.partes).splitlines()]
    limpias, en_blanco = [], False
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


def extraer(html: str, url: str, marca: str, modelo: str) -> dict:
    validar_url(url, {urlparse(url).hostname or ""})
    markdown, titulo = html_a_markdown(html)
    return {
        "markdown": markdown,
        "fuente": titulo or urlparse(url).hostname or "",
        "url": url,
        "hash_contenido": hashlib.sha256(markdown.encode()).hexdigest()[:32],
        "paginas": markdown.count("<!-- pagina:"),
        "advertencias": [],
        "metadatos": {"tipo": "html", "marca": marca, "modelo": modelo},
    }
