"""Clientes HTTP de C-05: C-06 (lecturas), C-03 (alertas) y C-04 (diagnósticos).
Tiempo límite corto y sin seguir redirecciones (API7:2023). Los tokens de servicio
se firman en el momento del envío y nunca se registran.
"""
import os
import json
import logging
from datetime import datetime

import httpx
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from ...correlacion import cabecera_de_correlacion, campo_de_correlacion
from ...dominio.modelos import LecturaResumen, MaquinaAEvaluar, PuntajeDeRiesgo
from ...dominio.errores import ServicioExternoRechazo
from .claves_de_servicio import clave_privada
from .token_servicio import emitir


def _verificar(r: httpx.Response) -> None:
    """DT-27: un estado de error se traduce a un error del dominio; `httpx` no cruza el puerto."""
    try:
        r.raise_for_status()
    except httpx.HTTPStatusError:
        raise ServicioExternoRechazo(r.status_code) from None


def _registrar_fallo(alerta_id: int, motivo: str, estado: int | None = None) -> None:
    """Traza de seguridad: ids, motivo y estado HTTP. Nunca token, clave, cabeceras ni cuerpo de error."""
    evento = {"evento": "diagnostico_no_solicitado", "motivo": motivo, "alerta_id": alerta_id, **campo_de_correlacion()}
    if estado is not None:
        evento["estado"] = estado
    logging.getLogger("seguridad").warning(json.dumps(evento, ensure_ascii=False, sort_keys=True))


def _verificar_tls():
    """DT-08: en producción los clientes verifican a los servidores con la CA local; en pruebas no hay archivo."""
    ruta = os.environ.get("CA_CERT_FILE", "/run/secrets/ca.crt")
    return ruta if os.path.exists(ruta) else True


LIMITE_DE_LECTURAS = 5000  # DT-27: máximo que acepta C-06; sin él, C-06 corta en silencio en 1000


class ClienteTelemetria:
    def __init__(self, url_base: str, privada_sa03: Ed25519PrivateKey, http: httpx.Client | None = None):
        self._http = http or httpx.Client(base_url=url_base, timeout=5.0, follow_redirects=False, verify=_verificar_tls())
        self._clave = privada_sa03

    def recientes(self, pyme_id: int, maquina_id: int, desde: datetime, hasta: datetime) -> list[LecturaResumen]:
        r = self._http.get("/v1/lecturas", params={"pyme_id": pyme_id, "maquina_id": maquina_id, "desde": desde.isoformat(), "hasta": hasta.isoformat(),
                                                  "limite": LIMITE_DE_LECTURAS},
                           headers={"Authorization": f"Bearer {emitir('SA-03', self._clave, 'lecturas:leer', pyme_id, audiencia='ms-telemetria')}", **cabecera_de_correlacion()})
        _verificar(r)
        return [LecturaResumen(id=x["id"], marca_de_tiempo=x["marca_de_tiempo"], valores=x["valores"]) for x in r.json()]


class ClienteMaquinasNucleo:
    """ADR 0014/0055: lista `(pyme, máquina, umbral)` desde C-03 para alimentar el lote.

    El token de SA-03 lleva `pyme=0` porque el ámbito `maquinas:leer:todas` es de plataforma:
    el número identifica a la cuenta de servicio, no filtra datos. La ruta es interna y C-02
    devuelve 404 para `/api/interno/`.
    """

    def __init__(self, url_base: str, privada_sa03: Ed25519PrivateKey | None = None, http: httpx.Client | None = None):
        self._http = http or httpx.Client(base_url=url_base, timeout=5.0, follow_redirects=False, verify=_verificar_tls())
        self._clave = privada_sa03

    def listar(self) -> list[MaquinaAEvaluar]:
        clave = self._clave or clave_privada("SA-03")
        r = self._http.get("/api/interno/v1/maquinas/",
                           headers={"Authorization": f"Bearer {emitir('SA-03', clave, 'maquinas:leer:todas', 0, audiencia='nucleo')}",
                                    **cabecera_de_correlacion()})
        _verificar(r)
        return [MaquinaAEvaluar(pyme_id=m["pyme_id"], maquina_id=m["maquina_id"], umbral=m["umbral"])
                for m in r.json()["maquinas"]]


class ClienteAlertasNucleo:
    def __init__(self, url_base: str, privada_sa03: Ed25519PrivateKey | None = None, http: httpx.Client | None = None):
        self._http = http or httpx.Client(base_url=url_base, timeout=5.0, follow_redirects=False, verify=_verificar_tls())
        self._clave = privada_sa03

    def crear(self, puntaje: PuntajeDeRiesgo) -> int | None:
        try:
            clave = self._clave or clave_privada("SA-03")
            if clave is None:
                logging.getLogger("seguridad").warning(json.dumps({
                    "evento": "alerta_no_creada", "motivo": "sin_token",
                    "pyme_id": puntaje.pyme_id, "maquina_id": puntaje.maquina_id, **campo_de_correlacion(),
                }, sort_keys=True))
                return None
            r = self._http.post("/api/interno/v1/alertas/", json={"maquina_id": puntaje.maquina_id, "puntaje": puntaje.valor, "umbral": puntaje.umbral},
                                headers={"Authorization": f"Bearer {emitir('SA-03', clave, 'alertas:crear', puntaje.pyme_id, audiencia='nucleo')}", **cabecera_de_correlacion()})
            _verificar(r)
            try:
                id_alerta = r.json().get("id")
            except (ValueError, AttributeError):
                return None  # un C-03 antiguo no devuelve id: se creó la alerta pero no se puede citar
            return id_alerta if isinstance(id_alerta, int) else None
        except Exception:
            logging.getLogger("seguridad").warning(json.dumps({
                "evento": "alerta_no_creada", "motivo": "error_de_red",
                "pyme_id": puntaje.pyme_id, "maquina_id": puntaje.maquina_id,
            }, sort_keys=True))
            return None


class ClienteDiagnosticosC04:
    """Pide a C-04 el diagnóstico de una alerta, firmado como SA-01 (Matriz §6.2).

    Sin privada, con respuesta no 2xx o con error de red: registra el evento y devuelve None.
    Nunca lanza: un fallo aguas abajo no puede romper el lote de C-05.
    """

    RUTA = "/v1/diagnosticos"

    def __init__(self, url_base: str, privada_sa01: Ed25519PrivateKey | None = None, http: httpx.Client | None = None):
        self._http = http or httpx.Client(base_url=url_base, timeout=5.0, follow_redirects=False, verify=_verificar_tls())
        self._clave = privada_sa01

    def solicitar(self, *, pyme_id: int, maquina_id: int, alerta_id: int) -> str | None:
        try:
            clave = self._clave or clave_privada("SA-01")
            if clave is None:
                _registrar_fallo(alerta_id, "sin_token")
                return None
            token = emitir("SA-01", clave, "diagnosticos:iniciar", pyme_id, audiencia="ms-agentes")
            r = self._http.post(self.RUTA, json={"pyme_id": pyme_id, "maquina_id": maquina_id, "alerta_id": alerta_id},
                                headers={"Authorization": f"Bearer {token}", **cabecera_de_correlacion()})
            if not 200 <= r.status_code < 300:
                _registrar_fallo(alerta_id, "respuesta_no_2xx", r.status_code)
                return None
            try:
                datos = r.json()
            except ValueError:
                return None
            return datos.get("traza_id") if isinstance(datos, dict) else None
        except Exception:  # httpx, ParseError, etc.: cualquier fallo aguas abajo se convierte en "sin diagnóstico"
            _registrar_fallo(alerta_id, "error_de_red")
            return None
