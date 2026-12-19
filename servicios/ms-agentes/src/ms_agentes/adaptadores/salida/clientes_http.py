"""Herramientas T-01 a T-05 contra C-06, C-05 y C-03 (Matriz §6.3).

Siempre con el token firmado de SA-02, la PYME del contexto, timeout corto y sin
seguir redirecciones (API7:2023). Ningún método aprueba, edita ni envía una orden.
"""
import os
from datetime import datetime

import httpx
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from ...correlacion import cabecera_de_correlacion
from ...dominio.errores import BorradorYaCreado, ServicioExternoRechazo
from ...dominio.modelos import (ComponenteDeFicha, Diagnostico, FichaTecnica, FragmentoDeConocimiento, LecturaResumen,
                                ParoResumen, Repuesto, Riesgo)
from .token_servicio import emitir


# DT-62: `aud` es el servicio de destino. El nombre DNS interno decide la audiencia;
# un destino desconocido queda con la audiencia de pruebas, que ningún servicio de producción acepta.
AUDIENCIAS_POR_HOST = {
    "django": "nucleo",
    "ms-telemetria": "ms-telemetria",
    "ms-prediccion": "ms-prediccion",
    "ms-conocimiento": "ms-conocimiento",
    "ms-ingesta": "ms-ingesta",
}


def _verificar(r: httpx.Response) -> None:
    """DT-27: un estado de error se traduce a un error del dominio; `httpx` no cruza el puerto."""
    try:
        r.raise_for_status()
    except httpx.HTTPStatusError:
        raise ServicioExternoRechazo(r.status_code) from None


def verificar_tls():
    """DT-08: en producción los clientes verifican a los servidores con la CA local; en pruebas no hay archivo."""
    ruta = os.environ.get("CA_CERT_FILE", "/run/secrets/ca.crt")
    return ruta if os.path.exists(ruta) else True


class _Base:
    def __init__(self, url_base: str, privada_sa02: Ed25519PrivateKey, http: httpx.Client | None = None):
        self._http = http or httpx.Client(base_url=url_base, timeout=5.0, follow_redirects=False, verify=verificar_tls())
        self._clave = privada_sa02
        self._audiencia = AUDIENCIAS_POR_HOST.get(self._http.base_url.host, "fabpilot")

    def _cab(self, scope: str, pyme_id: int, alcance: str = "") -> dict:
        token = emitir('SA-02', self._clave, scope, pyme_id, audiencia=self._audiencia, alcance=alcance)
        return {"Authorization": f"Bearer {token}", **cabecera_de_correlacion()}


class ClienteOutbox(_Base):
    """Ola 5: reclama y libera filas del outbox de C-03 con SA-02 (`pyme=0`, ámbito de plataforma)."""

    def reclamar(self) -> dict | None:
        r = self._http.post("/api/interno/v1/diagnosticos/reclamar/",
                            headers=self._cab("diagnosticos:crear", 0, alcance="plataforma"))
        _verificar(r)
        datos = r.json()
        return datos if datos.get("pendiente") else None

    def liberar(self, diagnostico_id: int, lease: str) -> None:
        r = self._http.post("/api/interno/v1/diagnosticos/liberar/",
                            json={"diagnostico_id": diagnostico_id, "lease": lease},
                            headers=self._cab("diagnosticos:crear", 0, alcance="plataforma"))
        _verificar(r)


LIMITE_DE_LECTURAS = 5000  # DT-27: máximo que acepta C-06; sin él, C-06 corta en silencio en 1000


class ClienteTelemetria(_Base):
    def leer(self, pyme_id: int, maquina_id: int, desde: datetime, hasta: datetime) -> list[LecturaResumen]:
        r = self._http.get("/v1/lecturas", params={"pyme_id": pyme_id, "maquina_id": maquina_id,
                                                  "desde": desde.isoformat(), "hasta": hasta.isoformat(),
                                                  "limite": LIMITE_DE_LECTURAS},
                           headers=self._cab("lecturas:leer", pyme_id))
        _verificar(r)
        return [LecturaResumen(**x) for x in r.json()]


class ClientePrediccion(_Base):
    def consultar(self, pyme_id: int, maquina_id: int) -> Riesgo | None:
        r = self._http.get("/v1/riesgo", params={"pyme_id": pyme_id, "maquina_id": maquina_id},
                           headers=self._cab("riesgo:leer", pyme_id))
        if r.status_code == 404:
            return None
        _verificar(r)
        d = r.json()
        return Riesgo(valor=d["valor"], umbral=d["umbral"])


class ClienteConocimiento(_Base):
    """C-10 extraído (ADR 0044): el buscador de T-07 ya no pasa por C-03."""

    def buscar(self, *, pyme_id: int, marca: str, modelo: str, consulta: str) -> list[FragmentoDeConocimiento]:
        r = self._http.post("/v1/buscar", json={"marca": marca, "modelo": modelo, "consulta": consulta},
                            headers=self._cab("conocimiento:leer", pyme_id))
        _verificar(r)
        return [FragmentoDeConocimiento(**x) for x in r.json()]


class ClienteNucleo(_Base):
    """T-03, T-04 y T-05: los únicos caminos de acción del Asistente de IA hacia C-03."""

    def leer(self, pyme_id: int, maquina_id: int, desde: datetime) -> list[ParoResumen]:
        r = self._http.get("/api/interno/v1/paros/", params={"maquina_id": maquina_id, "desde": desde.isoformat()},
                           headers=self._cab("paros:leer", pyme_id))
        _verificar(r)
        return [ParoResumen(**x) for x in r.json()["paros"]]

    def buscar(self, pyme_id: int, texto: str) -> list[Repuesto]:
        r = self._http.get("/api/interno/v1/repuestos/", params={"texto": texto[:80]},
                           headers=self._cab("catalogo:leer", pyme_id))
        _verificar(r)
        return [Repuesto(**x) for x in r.json()["repuestos"]]

    def nombres(self, pyme_id: int) -> frozenset[str]:
        """RNF-06: nombres de la PYME para enmascararlos antes de enviar datos a NIM o a la traza."""
        r = self._http.get("/api/interno/v1/personas/", headers=self._cab("personas:leer", pyme_id))
        _verificar(r)
        return frozenset(r.json()["nombres"])

    def crear(self, pyme_id: int, alerta_id: int, repuesto_id: int, cantidad: int, traza_id: str = "") -> str:
        r = self._http.post("/api/interno/v1/borradores/",
                            json={"alerta_id": alerta_id, "repuesto_id": repuesto_id,
                                  "cantidad": cantidad, "traza_id": traza_id},
                            headers=self._cab("borradores:crear", pyme_id))
        if r.status_code == 409:  # C-03: una alerta, un borrador. Un reintento tras un fallo posterior ya lo encuentra hecho.
            raise BorradorYaCreado("C-03 ya tiene el borrador de esta alerta.")
        _verificar(r)
        return str(r.json()["id"])

    def guardar(self, *, pyme_id: int, maquina_id: int, alerta_id: int, diagnostico: Diagnostico, traza_id: str) -> None:
        """Entrega el resultado a C-03 con SA-02; nunca aprueba ni envía nada (LLM06:2025)."""
        r = self._http.post(
            "/api/interno/v1/diagnosticos/",
            json={
                "alerta_id": alerta_id, "maquina_id": maquina_id,
                "estado": diagnostico.estado.value,
                "causa_probable": diagnostico.causa_probable or "",
                "traza_id": traza_id,
                "duracion_ms": 0,
                "evidencia": [cita.model_dump() for cita in diagnostico.evidencia_detalle],
            },
            headers=self._cab("diagnosticos:crear", pyme_id),
        )
        _verificar(r)

    def informar_etapa(self, *, pyme_id: int, maquina_id: int, alerta_id: int, traza_id: str, etapa: str) -> None:
        """F1: etapa real del caso de uso; C-03 decide si el Diagnóstico sigue En proceso."""
        r = self._http.post(
            "/api/interno/v1/diagnosticos/progreso/",
            json={"alerta_id": alerta_id, "maquina_id": maquina_id, "traza_id": traza_id, "etapa": etapa},
            headers=self._cab("diagnosticos:crear", pyme_id),
        )
        _verificar(r)

    def buscar_ficha(self, pyme_id: int, marca: str, modelo: str) -> FichaTecnica | None:
        r = self._http.get("/api/interno/v1/fichas/", params={"marca": marca, "modelo": modelo},
                           headers=self._cab("fichas:leer", pyme_id))
        if r.status_code == 404:
            return None
        _verificar(r)
        d = r.json()
        return FichaTecnica(
            id=d.get("ficha_id"),
            marca=d["marca"], modelo=d["modelo"],
            componentes=[ComponenteDeFicha(**c) for c in d["componentes"]],
            fuentes=d.get("fuentes", []),
            uso_previsto=str(d.get("uso_previsto") or "")[:500],
            mantenimiento=list(d.get("mantenimiento") or [])[:20],
            markdown=str(d.get("markdown") or "")[:4000],
        )
