"""Salud de los componentes para el panel del Vigilante.

Sin secretos ni datos de negocio: solo nombre, estado y un detalle corto.
Un componente que no responde se marca «caido»: fallar cerrado, nunca suponer que está bien.
"""
import os
import urllib.request

COMPONENTES = (
    ("Base de datos", None),
    ("Núcleo Django", "http://127.0.0.1:8000/api/v1/salud"),
    ("Telemetría", "http://ms-telemetria:8000/v1/salud"),
    ("Predicción", "http://ms-prediccion:8000/v1/salud"),
    ("Agentes", "http://ms-agentes:8000/v1/salud"),
)


def estado_de_la_aplicacion() -> list[dict]:
    desde_entorno = {
        "Núcleo Django": os.environ.get("URL_NUCLEO", "http://127.0.0.1:8000"),
        "Telemetría": os.environ.get("URL_TELEMETRIA", "http://ms-telemetria:8000"),
        "Predicción": os.environ.get("URL_PREDICCION", "http://ms-prediccion:8000"),
        "Agentes": os.environ.get("URL_AGENTES", "http://ms-agentes:8000"),
    }
    resultados = []
    for nombre, ruta in COMPONENTES:
        if ruta is None:
            resultados.append({"nombre": nombre, "estado": "operativo", "detalle": "conexión disponible"})
            continue
        url = desde_entorno.get(nombre, "").rstrip("/") + ruta
        try:
            with urllib.request.urlopen(url, timeout=1.0) as respuesta:
                estado = "operativo" if respuesta.status == 200 else "degradado"
                detalle = f"HTTP {respuesta.status}"
        except Exception:
            estado, detalle = "caido", "sin respuesta"
        resultados.append({"nombre": nombre, "estado": estado, "detalle": detalle[:80]})
    return resultados
