"""Adaptador HTTP hacia la web. Allowlist, robots, sin redirects, tamaño y tipo acotados."""
from urllib.parse import urlparse

import httpx

from ...dominio.errores import ContenidoNoUtilizable, FuenteNoPermitida
from ...dominio.extraer import validar_url

MAX_BYTES = 10 * 1024 * 1024
MAX_ROBOTS = 100_000
TIPOS = {"text/html", "application/xhtml+xml", "text/plain", "text/markdown", "application/pdf"}
AGENTE = "FabPilotBot/1.0"
PRODUCTO = AGENTE.split("/")[0].lower()  # lo que se compara con `User-agent:`


def _grupos_de_robots(texto: str) -> list[dict]:
    """Grupos `User-agent` con sus reglas, como los define RFC 9309 (un grupo empieza al repetir el agente)."""
    grupos, actual = [], None
    for linea in texto.splitlines():
        clave, _, valor = linea.partition("#")[0].partition(":")
        clave, valor = clave.strip().lower(), valor.strip()
        if clave == "user-agent":
            if actual is None or actual["reglas"]:
                actual = {"agentes": [], "reglas": []}
                grupos.append(actual)
            actual["agentes"].append(valor.split("/")[0].lower())
        elif clave in ("allow", "disallow") and actual is not None:
            actual["reglas"].append((clave, valor))
    return grupos


def _robots_permite(texto: str, ruta: str) -> bool:
    """Gana el grupo de nuestro producto; si no hay, el genérico. Dentro, la regla más larga."""
    grupos = _grupos_de_robots(texto)
    mios = [g for g in grupos if PRODUCTO in g["agentes"]] or [g for g in grupos if "*" in g["agentes"]]
    decision = None  # (longitud de la regla, permite)
    for grupo in mios:
        for clave, valor in grupo["reglas"]:
            if valor and ruta.startswith(valor):
                candidata = (len(valor), clave == "allow")
                if decision is None or candidata[0] > decision[0] or (candidata[0] == decision[0] and candidata[1]):
                    decision = candidata
    return decision is None or decision[1]


class DescargadorHttp:
    def __init__(self, permitidos: set[str], cliente=None):
        self.permitidos = {h.lower() for h in permitidos}
        self.cliente = cliente or httpx.Client(
            follow_redirects=False, timeout=httpx.Timeout(connect=5.0, read=20.0, write=5.0, pool=5.0),
            headers={"User-Agent": AGENTE},
        )

    def descargar(self, url: str) -> tuple[bytes, str]:
        validar_url(url, self.permitidos)
        if not self._robots_permiten(url):
            raise FuenteNoPermitida("robots_denegado")
        try:
            with self.cliente.stream("GET", url, follow_redirects=False) as respuesta:
                if respuesta.status_code != 200:
                    raise ContenidoNoUtilizable(f"http_{respuesta.status_code}")
                tipo = respuesta.headers.get("content-type", "").split(";")[0].strip().lower()
                if tipo not in TIPOS:
                    raise ContenidoNoUtilizable("tipo_no_soportado")
                datos = b""
                for trozo in respuesta.iter_bytes():
                    datos += trozo
                    if len(datos) > MAX_BYTES:
                        raise ContenidoNoUtilizable("demasiado_grande")
        except httpx.HTTPError:
            raise ContenidoNoUtilizable("descarga_fallida") from None
        return datos, tipo

    def _robots_permiten(self, url: str) -> bool:
        partes = urlparse(url)
        robots = f"{partes.scheme}://{partes.netloc}/robots.txt"
        try:
            with self.cliente.stream("GET", robots, follow_redirects=False) as respuesta:
                if respuesta.status_code == 404:
                    return True
                if respuesta.status_code != 200:
                    return False
                texto = b""
                for trozo in respuesta.iter_bytes():
                    texto += trozo
                    if len(texto) > MAX_ROBOTS:
                        return False  # un robots enorme no se puede interpretar entero: fallar cerrado
        except httpx.HTTPError:
            return False  # fallar cerrado: sin robots verificable no se descarga
        return _robots_permite(texto.decode("utf-8", "replace"), partes.path)
