"""Adaptador HTTP hacia la web. Allowlist, robots, sin redirects, tamaño y tipo acotados."""
from urllib.parse import urlparse

import httpx

from ...dominio.errores import ContenidoNoUtilizable, FuenteNoPermitida
from ...dominio.extraer import validar_url

MAX_BYTES = 10 * 1024 * 1024
TIPOS = {"text/html", "application/xhtml+xml", "text/plain"}
AGENTE = "FabPilotBot/1.0"


class DescargadorHttp:
    def __init__(self, permitidos: set[str], cliente=None):
        self.permitidos = {h.lower() for h in permitidos}
        self.cliente = cliente or httpx.Client(
            follow_redirects=False, timeout=httpx.Timeout(connect=5.0, read=20.0, write=5.0, pool=5.0),
            headers={"User-Agent": AGENTE},
        )

    def descargar(self, url: str) -> tuple[str, str]:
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
        return datos.decode(respuesta.encoding or "utf-8", errors="replace"), tipo

    def _robots_permiten(self, url: str) -> bool:
        partes = urlparse(url)
        robots = f"{partes.scheme}://{partes.netloc}/robots.txt"
        try:
            respuesta = self.cliente.get(robots, follow_redirects=False)
        except httpx.HTTPError:
            return False  # fallar cerrado: sin robots verificable no se descarga
        if respuesta.status_code == 404:
            return True
        if respuesta.status_code >= 500:
            return False
        if respuesta.status_code != 200:
            return False
        aplica, denegadas = False, []
        for linea in respuesta.text.splitlines():
            clave, _, valor = linea.partition(":")
            clave, valor = clave.strip().lower(), valor.strip()
            if clave == "user-agent":
                aplica = valor in ("*", AGENTE)
            elif clave == "disallow" and aplica and valor:
                denegadas.append(valor)
        return not any(partes.path.startswith(regla) for regla in denegadas)
