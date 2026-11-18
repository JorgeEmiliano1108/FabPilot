"""T-01 → C-06, T-02 → C-05 (reales). T-03/T-04/T-05 → C-03: los endpoints aún no existen (HU-06/HU-07), por eso fallan de forma explícita.
Siempre con el token de SA-02, tiempo límite corto y sin seguir redirecciones (API7:2023)."""
from datetime import datetime

import httpx
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from ...dominio.modelos import LecturaResumen, ParoResumen, Repuesto, Riesgo
from ..observabilidad import cabecera_saliente
from .token_servicio import emitir


class _Base:
    def __init__(self, url_base: str, privada_sa02: Ed25519PrivateKey, http: httpx.Client | None = None):
        self._http = http or httpx.Client(base_url=url_base, timeout=5.0, follow_redirects=False)
        self._clave = privada_sa02

    def _cab(self, scope: str, pyme_id: int) -> dict:
        return {"Authorization": f"Bearer {emitir('SA-02', self._clave, scope, pyme_id)}", **cabecera_saliente()}


class ClienteTelemetria(_Base):
    def leer(self, pyme_id: int, maquina_id: int, desde: datetime, hasta: datetime) -> list[LecturaResumen]:
        r = self._http.get("/v1/lecturas", params={"pyme_id": pyme_id, "maquina_id": maquina_id, "desde": desde.isoformat(), "hasta": hasta.isoformat()},
                           headers=self._cab("lecturas:leer", pyme_id))
        r.raise_for_status()
        return [LecturaResumen(**x) for x in r.json()]


class ClientePrediccion(_Base):
    def consultar(self, pyme_id: int, maquina_id: int) -> Riesgo | None:
        r = self._http.get("/v1/riesgo", params={"pyme_id": pyme_id, "maquina_id": maquina_id}, headers=self._cab("riesgo:leer", pyme_id))
        if r.status_code == 404:
            return None
        r.raise_for_status()
        d = r.json()
        return Riesgo(valor=d["valor"], umbral=d["umbral"])


class NucleoPendiente:
    """Marcador: los endpoints de C-03 para T-03, T-04 y T-05 son del Sprint 1-2. Falla con un mensaje claro, no en silencio."""

    def leer(self, pyme_id: int, maquina_id: int, desde: datetime) -> list[ParoResumen]:
        raise NotImplementedError("T-03: falta el endpoint de historial de paros en C-03 (HU-06).")

    def buscar(self, pyme_id: int, texto: str) -> list[Repuesto]:
        raise NotImplementedError("T-04: falta el endpoint de catálogo en C-03 (HU-07).")

    def crear(self, pyme_id: int, alerta_id: int, repuesto_id: int, cantidad: int) -> str:
        raise NotImplementedError("T-05: falta el endpoint de borradores en C-03 (HU-07).")
