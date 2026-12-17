#!/usr/bin/env python3
"""Correlaciona los logs de una sesión de usabilidad (app, proxy y servicios).

Une las líneas JSON por `request_id`, mide la latencia del proxy y marca anomalías:
peticiones sin respuesta de un componente, 5xx, latencias fuera del presupuesto,
secretos o datos personales en los logs y PYMEs inesperadas.

Uso: correlacionar.py <directorio> [--pyme N ...] [--latencia-s S] [--autoprueba]
Sale 1 si hay anomalías. `--autoprueba` ejecuta sus propias pruebas con logs sintéticos.
"""
import argparse
import json
import re
import statistics
import sys
import tempfile
from pathlib import Path

SECRETOS = [
    ("token", re.compile(r"Bearer\s+[A-Za-z0-9._-]{20,}")),
    ("jwt", re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
    ("stripe", re.compile(r"(?:sk|pk)_(?:test|live)_[A-Za-z0-9]{10,}|whsec_[A-Za-z0-9]{10,}")),
    ("correo", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),
]


def leer(directorio):
    """(archivo, línea, cruda, dato) por cada línea JSON de los .log y .logcat del directorio."""
    for ruta in sorted(Path(directorio).glob("*.log*")):
        for numero, cruda in enumerate(ruta.read_text(errors="replace").splitlines(), 1):
            inicio = cruda.find("{")
            if inicio < 0:
                continue
            try:
                dato = json.loads(cruda[inicio:])
            except json.JSONDecodeError:
                continue
            if isinstance(dato, dict):
                yield ruta.name, numero, cruda, dato


def _fuente(archivo, dato):
    if archivo.endswith(".logcat") or dato.get("logger") == "app":
        return "app"
    return "proxy" if dato.get("logger") == "proxy" else "servidor"


def analizar(directorio, pymes=(), latencia_s=2.0):
    lineas = list(leer(directorio))
    por_id, anomalias = {}, []
    fuentes = {"app": 0, "proxy": 0, "servidor": 0}
    latencias = {}

    for archivo, numero, cruda, dato in lineas:
        fuente = _fuente(archivo, dato)
        fuentes[fuente] += 1
        rid = dato.get("request_id") or dato.get("id")
        if rid:
            por_id.setdefault(rid, set()).add(fuente)
        estado = dato.get("estado") or dato.get("status")
        if fuente == "proxy":
            ruta = dato.get("ruta", "?")
            duracion = dato.get("duracion_s")
            if isinstance(duracion, (int, float)):
                latencias.setdefault(ruta, []).append(float(duracion))
                if duracion > latencia_s:
                    anomalias.append(f"{archivo}:{numero} latencia {duracion:.2f}s > {latencia_s}s en {ruta}")
            if isinstance(estado, int) and estado >= 500:
                anomalias.append(f"{archivo}:{numero} {estado} en {ruta} (request_id {rid})")
            # Un 4xx del propio nginx (sin upstream) no debe llegar al núcleo; el resto sí.
            if rid and estado and estado < 500 and dato.get("upstream_s"):
                if "servidor" not in por_id[rid]:
                    anomalias.append(f"{archivo}:{numero} {ruta} {estado}: el proxy respondió pero no hay línea del servidor ({rid})")
        for nombre, patron in SECRETOS:
            if patron.search(cruda):
                anomalias.append(f"{archivo}:{numero} posible {nombre} en el log")
        if pymes and isinstance(dato.get("pyme_id"), int) and dato["pyme_id"] not in pymes and dato["pyme_id"] != 0:
            anomalias.append(f"{archivo}:{numero} pyme_id {dato['pyme_id']} fuera de {sorted(pymes)}")

    for rid, vistas in por_id.items():
        if "proxy" in vistas and "app" in vistas and "servidor" not in vistas:
            anomalias.append(f"{rid}: la app y el proxy lo vieron, el servidor no")

    resumen = {ruta: {"n": len(v), "p50_s": round(statistics.median(v), 3),
                     "p95_s": round(sorted(v)[max(0, int(len(v) * 0.95) - 1)], 3)}
               for ruta, v in sorted(latencias.items())}
    return {"lineas": len(lineas), "fuentes": fuentes, "latencias": resumen, "anomalias": anomalias}


def _autoprueba():
    with tempfile.TemporaryDirectory() as d:
        Path(d, "proxy.log").write_text("\n".join([
            json.dumps({"logger": "proxy", "evento": "acceso", "request_id": "a" * 32, "ruta": "/api/v1/x/",
                        "estado": 200, "duracion_s": 0.1, "upstream_s": "0.05"}),
            json.dumps({"logger": "proxy", "evento": "acceso", "request_id": "b" * 32, "ruta": "/api/v1/y/",
                        "estado": 502, "duracion_s": 3.5, "upstream_s": ""}),
        ]) + "\n")
        Path(d, "app.logcat").write_text(
            'I/flutter: ' + json.dumps({"logger": "app", "evento": "http", "request_id": "a" * 32, "estado": 200}) + "\n"
            'I/flutter: ' + json.dumps({"logger": "app", "evento": "http", "request_id": "b" * 32, "estado": 502}) + "\n")
        Path(d, "django.log").write_text(
            json.dumps({"logger": "django.request", "request_id": "a" * 32, "status": 200}) + "\n")
        r = analizar(d, pymes=(7,))
        tipos = " ".join(r["anomalias"])
        assert r["fuentes"] == {"app": 2, "proxy": 2, "servidor": 1}, r["fuentes"]
        assert "502" in tipos and "latencia" in tipos, tipos
        assert "el servidor no" in tipos, tipos  # b no tiene línea del servidor
        assert r["latencias"]["/api/v1/x/"]["p50_s"] == 0.1
        Path(d, "fuga.log").write_text(
            json.dumps({"logger": "proxy", "request_id": "c" * 32, "detalle": "Bearer abcdefghijklmnopqrstuvwxyz012345"}) + "\n")
        assert "token" in " ".join(analizar(d)["anomalias"])
    print("autoprueba: OK")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("directorio", nargs="?")
    p.add_argument("--pyme", type=int, action="append", default=[])
    p.add_argument("--latencia-s", type=float, default=2.0)
    p.add_argument("--autoprueba", action="store_true")
    a = p.parse_args()
    if a.autoprueba:
        _autoprueba()
        return 0
    if not a.directorio:
        p.error("falta el directorio de la captura")
    r = analizar(a.directorio, pymes=tuple(a.pyme), latencia_s=a.latencia_s)
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 1 if r["anomalias"] else 0


if __name__ == "__main__":
    sys.exit(main())
