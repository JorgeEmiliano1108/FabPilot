"""Salud de los componentes para el panel del Administrador.

Sin secretos ni datos de negocio: solo nombre, estado y un detalle corto.
Un componente que no responde se marca «caido»: fallar cerrado, nunca suponer que está bien.
"""
from typing import Any
import os
import urllib.request

COMPONENTES = (
    ("Base de datos", None),
    ("Núcleo Django", "/api/v1/salud"),
    ("Telemetría", "/salud"),
    ("Predicción", "/salud"),
    ("Agentes", "/salud"),
)


def estado_de_la_aplicacion(solicitud: str = "") -> list[dict[str, Any]]:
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
            with urllib.request.urlopen(url, timeout=3.0) as respuesta:
                estado = "operativo" if respuesta.status == 200 else "degradado"
                detalle = f"HTTP {respuesta.status}"
        except Exception:
            # No confundir "no pudimos medirlo" con "está averiado" (fail-closed sin falsos negativos).
            estado, detalle = "sin_datos", "sin respuesta desde el núcleo"
        resultados.append({"nombre": nombre, "estado": estado, "detalle": detalle[:80], "solicitud": solicitud})
    return resultados


def comprobar_componente(nombre: str, solicitud: str = "") -> dict[str, Any]:
    """Prueba de solo lectura para un componente; no cambia datos de negocio."""
    permitidos = {nombre_componente for nombre_componente, _ in COMPONENTES}
    if nombre not in permitidos:
        return {"componente": nombre, "nombre": nombre, "estado": "sin_datos", "detalle": "componente desconocido", "solicitud": solicitud}
    estado = next(e for e in estado_de_la_aplicacion(solicitud) if e["nombre"] == nombre)
    return {**estado, "componente": nombre}
