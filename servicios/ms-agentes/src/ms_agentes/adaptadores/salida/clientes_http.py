"""T-01 → C-06, T-02 → C-05 (reales). T-03/T-04/T-05 → C-03 (F-5, DT-17): endpoints internos con SA-02 y su PYME del token (Matriz §6.2).
Siempre con el token de SA-02, tiempo límite corto y sin seguir redirecciones (API7:2023)."""
from datetime import datetime

import httpx
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from ...dominio.errores import ServidorNoDisponible
from ...dominio.modelos import LecturaResumen, ParoResumen, Repuesto, Riesgo
from ..observabilidad import cabecera_saliente
from .token_servicio import emitir


class _Base:
    def __init__(self, url_base: str, privada_sa02: Ed25519PrivateKey, http: httpx.Client | None = None):
        self._http = http or httpx.Client(base_url=url_base, timeout=5.0, follow_redirects=False)
        self._clave = privada_sa02

    def _cab(self, scope: str, pyme_id: int) -> dict:
        return {"Authorization": f"Bearer {emitir('SA-02', self._clave, scope, pyme_id)}", **cabecera_saliente()}

    def _peticion(self, servicio: str, metodo, url: str, *, permitir_404: bool = False, **kwargs) -> httpx.Response:
        """Traduce errores de httpx a error de dominio (TL-4): ni `HTTPStatusError` ni `RequestError` cruzan el puerto."""
        try:
            r = metodo(url, **kwargs)
            if permitir_404 and r.status_code == 404:
                return r
            r.raise_for_status()
            return r
        except httpx.HTTPStatusError as e:
            raise ServidorNoDisponible(servicio, e.response.status_code) from None
        except httpx.RequestError:
            raise ServidorNoDisponible(servicio) from None


class ClienteTelemetria(_Base):
    def leer(self, pyme_id: int, maquina_id: int, desde: datetime, hasta: datetime, limite: int = 5000) -> list[LecturaResumen]:
        r = self._peticion("C-06", self._http.get, "/v1/lecturas", params={"pyme_id": pyme_id, "maquina_id": maquina_id, "desde": desde.isoformat(), "hasta": hasta.isoformat(), "limite": limite},
                           headers=self._cab("lecturas:leer", pyme_id))
        return [LecturaResumen(**x) for x in r.json()]


class ClientePrediccion(_Base):
    def consultar(self, pyme_id: int, maquina_id: int) -> Riesgo | None:
        r = self._peticion("C-05", self._http.get, "/v1/riesgo", permitir_404=True,
                           params={"pyme_id": pyme_id, "maquina_id": maquina_id}, headers=self._cab("riesgo:leer", pyme_id))
        if r.status_code == 404:
            return None
        d = r.json()
        return Riesgo(valor=d["valor"], umbral=d["umbral"])


class ClienteNucleo(_Base):
    """T-03/T-04/T-05 → C-03 (F-5): solo SA-02, alcance por herramienta y la PYME del token. Sin redirecciones (API7:2023)."""

    def leer(self, pyme_id: int, maquina_id: int, desde: datetime) -> list[ParoResumen]:
        r = self._peticion("C-03", self._http.get, "/api/interno/v1/paros/",
                           params={"maquina_id": maquina_id, "desde": desde.isoformat()}, headers=self._cab("paros:leer", pyme_id))
        return [ParoResumen(id=x["id"], inicio=datetime.fromisoformat(x["inicio"]),
                            fin=datetime.fromisoformat(x["fin"]) if x["fin"] else None,
                            tipo=x["tipo"], causa=x["causa"]) for x in r.json()]

    def buscar(self, pyme_id: int, texto: str) -> list[Repuesto]:
        r = self._peticion("C-03", self._http.get, "/api/interno/v1/repuestos/", params={"texto": texto},
                           headers=self._cab("repuestos:buscar", pyme_id))
        return [Repuesto(id=x["id"], nombre=x["nombre"], precio=float(x["precio"])) for x in r.json()]

    def crear(self, pyme_id: int, alerta_id: int, repuesto_id: int, cantidad: int) -> str:
        r = self._peticion("C-03", self._http.post, "/api/interno/v1/borradores/",
                           json={"alerta_id": alerta_id, "repuesto_id": repuesto_id, "cantidad": cantidad},
                           headers=self._cab("borradores:crear", pyme_id))
        return r.json()["id"]
