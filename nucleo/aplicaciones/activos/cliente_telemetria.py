"""Adaptador de salida hacia C-06 (ADR 0006 v2, ADR 0062, DT-86, ND-03).

C-03 pide la última Lectura por Máquina (para decidir el Modo y mostrar su antigüedad) y el
resumen de calidad del día (aceptadas frente a rechazadas). Firma como SA-01 con el único
alcance que necesita, `lecturas:leer`, y la PYME en el token: C-06 no deja leer otra. La clave
privada vive en un secreto Podman.

Si C-06 no responde, devuelve el valor vacío: el panel no se cae por un servicio ausente y
`modo_de` conserva su respaldo histórico (la Alerta). Un fallo de red no se confunde con
«no hay lecturas» ni con «sin rechazos»: quien consume distingue el vacío del cero.
"""
from typing import Any
import json
import logging
import time
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone

import jwt

from nucleo_comun.clave_de_servicio import cargar_clave_ed25519
from nucleo_comun.entorno import leer
from nucleo_comun.tls_interno import contexto_tls_interno

registro = logging.getLogger(__name__)

VIDA_DEL_TOKEN = 300  # segundos; el verificador de los servicios rechaza más
TIEMPO_DE_ESPERA = 3.0  # segundos; el panel no espera más por C-06


def _token(pyme_id: int) -> str:
    pem = leer("JWT_SA_01_PRIVADA", obligatorio=True)
    clave = cargar_clave_ed25519(pem)
    ahora = int(time.time())
    return jwt.encode(
        {"sub": "SA-01", "scope": "lecturas:leer", "pyme": pyme_id, "iat": ahora,
         "exp": ahora + VIDA_DEL_TOKEN, "aud": "ms-telemetria", "iss": "nucleo", "jti": uuid.uuid4().hex},
        clave, algorithm="EdDSA", headers={"kid": "SA-01"},
    )


def _consultar(pyme_id: int, ruta: str, parametros: dict[str, Any]) -> list[Any] | None:
    base = leer("URL_TELEMETRIA", "")
    if not base:
        return None
    peticion = urllib.request.Request(
        base.rstrip("/") + ruta + "?" + urllib.parse.urlencode(parametros),
        headers={"Authorization": f"Bearer {_token(pyme_id)}"},
    )
    try:
        with urllib.request.urlopen(peticion, timeout=TIEMPO_DE_ESPERA, context=contexto_tls_interno()) as respuesta:
            filas: list[Any] = json.loads(respuesta.read())
            return filas
    except Exception:
        # Sin URL válida, sin red o con un 4xx/5xx: se registra y se sigue sin el dato.
        registro.warning("No se pudo consultar C-06; el panel sigue con lo que tiene.")
        return None


def ultimas(pyme_id: int) -> dict[int, datetime]:
    """Última marca de tiempo por `maquina_id`. Una sola llamada por panel, no una por Máquina."""
    datos = _consultar(pyme_id, "/v1/lecturas/ultimas", {"pyme_id": pyme_id})
    if datos is None:
        return {}
    return {int(fila["maquina_id"]): datetime.fromisoformat(fila["marca_de_tiempo"]) for fila in datos}


def calidad(pyme_id: int, desde: datetime | None = None, hasta: datetime | None = None) -> dict[int, dict[str, Any]]:
    """Resumen de las últimas 24 h por `maquina_id`: aceptadas, rechazadas y motivos.

    Vacío si C-06 no responde: la app no debe pintar «sin rechazos» cuando no lo sabe.
    """
    hasta = hasta or datetime.now(timezone.utc)
    desde = desde or (hasta - timedelta(hours=24))
    datos = _consultar(pyme_id, "/v1/rechazos/resumen",
                       {"pyme_id": pyme_id, "desde": desde.isoformat(), "hasta": hasta.isoformat()})
    if datos is None:
        return {}
    return {int(fila["maquina_id"]): {
        "aceptadas": int(fila["aceptadas"]),
        "rechazadas": int(fila["rechazadas"]),
        "motivos": [{"motivo": str(m["motivo"]), "conteo": int(m["conteo"])} for m in fila["motivos"]],
    } for fila in datos}
