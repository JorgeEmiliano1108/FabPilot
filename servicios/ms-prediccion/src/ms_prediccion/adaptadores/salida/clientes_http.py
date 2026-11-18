"""Clientes HTTP de C-05: C-06 (lecturas) y C-03 (alertas). Tiempo límite corto y sin seguir redirecciones (API7:2023)."""
from datetime import datetime

import httpx
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from ...dominio.modelos import LecturaResumen, PuntajeDeRiesgo
from ..observabilidad import cabecera_saliente
from .token_servicio import emitir


class ClienteTelemetria:
    def __init__(self, url_base: str, privada_sa03: Ed25519PrivateKey, http: httpx.Client | None = None):
        self._http = http or httpx.Client(base_url=url_base, timeout=5.0, follow_redirects=False)
        self._clave = privada_sa03

    def recientes(self, pyme_id: int, maquina_id: int, desde: datetime, hasta: datetime) -> list[LecturaResumen]:
        r = self._http.get("/v1/lecturas", params={"pyme_id": pyme_id, "maquina_id": maquina_id, "desde": desde.isoformat(), "hasta": hasta.isoformat()},
                           headers={"Authorization": f"Bearer {emitir('SA-03', self._clave, 'lecturas:leer', pyme_id)}", **cabecera_saliente()})
        r.raise_for_status()
        return [LecturaResumen(id=x["id"], marca_de_tiempo=x["marca_de_tiempo"], valores=x["valores"]) for x in r.json()]


class ClienteAlertasNucleo:
    def __init__(self, url_base: str, privada_sa03: Ed25519PrivateKey, http: httpx.Client | None = None):
        self._http = http or httpx.Client(base_url=url_base, timeout=5.0, follow_redirects=False)
        self._clave = privada_sa03

    def crear(self, puntaje: PuntajeDeRiesgo) -> None:
        r = self._http.post("/api/interno/v1/alertas/", json={"maquina_id": puntaje.maquina_id, "puntaje": puntaje.valor, "umbral": puntaje.umbral},
                            headers={"Authorization": f"Bearer {emitir('SA-03', self._clave, 'alertas:crear', puntaje.pyme_id)}", **cabecera_saliente()})
        r.raise_for_status()
