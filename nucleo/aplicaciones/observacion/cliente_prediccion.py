"""Adaptador de salida hacia C-05 (ADR 0006 v2, ADR 0055).

La frescura se mide por el último Puntaje de riesgo calculado, no por `/salud` (ND-04): un
servicio que responde pero no evalúa es silencio con apariencia de salud. SA-02 firma con el
único alcance que necesita, `riesgo:leer`, y la PYME en el token.

Devuelve `None` cuando no hay Puntaje o no se pudo consultar: ambos casos exigen atención
distinta, pero ninguno puede tratarse como «al día».
"""
import logging
import urllib.error
import urllib.parse
from datetime import datetime


from nucleo_comun import cliente_interno
from nucleo_comun.entorno import leer

registro = logging.getLogger(__name__)

TIEMPO_DE_ESPERA = 3.0


def ultimo_puntaje(pyme_id: int, maquina_id: int) -> datetime | None:
    """`calculado_en` del último Puntaje de riesgo, o None si no hay o no se pudo consultar."""
    base = leer("URL_PREDICCION", "")
    if not base:
        return None
    consulta = urllib.parse.urlencode({"pyme_id": pyme_id, "maquina_id": maquina_id})
    try:
        datos = cliente_interno.pedir(base, f"/v1/riesgo?{consulta}", cuenta="SA-02", alcance="riesgo:leer",
                                      pyme_id=pyme_id, audiencia="ms-prediccion", espera=TIEMPO_DE_ESPERA)
        return datetime.fromisoformat(datos["calculado_en"])
    except urllib.error.HTTPError as error:
        if error.code != 404:  # 404 es «aún no hay puntaje», no un fallo de consulta
            registro.warning("C-05 respondió %s al consultar el último Puntaje.", error.code)
        return None
    except Exception:
        registro.warning("No se pudo consultar el último Puntaje en C-05.")
        return None
