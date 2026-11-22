"""Clientes HTTP de C-05: C-06 (lecturas) y C-03 (alertas). Tiempo límite corto y sin seguir redirecciones (API7:2023).

TL-4 (DT-27): los errores de `httpx` se traducen a `ServidorNoDisponible` aquí, en el adaptador; el dominio y los
puertos nunca ven una excepción de la biblioteca HTTP.
"""
from datetime import datetime

import httpx
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from ...dominio.errores import ServidorNoDisponible
from ...dominio.modelos import LecturaResumen, PuntajeDeRiesgo
from ..observabilidad import cabecera_saliente
from .token_servicio import emitir


class _Base:
    def __init__(self, url_base: str, privada_sa03: Ed25519PrivateKey, http: httpx.Client | None = None):
        self._http = http or httpx.Client(base_url=url_base, timeout=5.0, follow_redirects=False)
        self._clave = privada_sa03

    def _cab(self, scope: str, pyme_id: int) -> dict:
        return {"Authorization": f"Bearer {emitir('SA-03', self._clave, scope, pyme_id)}", **cabecera_saliente()}

    def _peticion(self, servicio: str, metodo, url: str, **kwargs) -> httpx.Response:
        try:
            r = metodo(url, **kwargs)
            r.raise_for_status()
            return r
        except httpx.HTTPStatusError as e:
            raise ServidorNoDisponible(servicio, e.response.status_code) from None
        except httpx.RequestError:
            raise ServidorNoDisponible(servicio) from None


class ClienteTelemetria(_Base):
    def recientes(self, pyme_id: int, maquina_id: int, desde: datetime, hasta: datetime, limite: int = 5000) -> list[LecturaResumen]:
        r = self._peticion(
            "C-06", self._http.get, "/v1/lecturas",
            params={"pyme_id": pyme_id, "maquina_id": maquina_id, "desde": desde.isoformat(), "hasta": hasta.isoformat(), "limite": limite},
            headers=self._cab("lecturas:leer", pyme_id),
        )
        return [LecturaResumen(id=x["id"], marca_de_tiempo=x["marca_de_tiempo"], valores=x["valores"]) for x in r.json()]


class ClienteAlertasNucleo(_Base):
    def crear(self, puntaje: PuntajeDeRiesgo) -> None:
        self._peticion(
            "C-03", self._http.post, "/api/interno/v1/alertas/",
            json={"maquina_id": puntaje.maquina_id, "puntaje": puntaje.valor, "umbral": puntaje.umbral},
            headers=self._cab("alertas:crear", puntaje.pyme_id),
        )
