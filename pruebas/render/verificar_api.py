#!/usr/bin/env python3
"""Verificación de lectura del flujo de datos contra Render (app en teléfono ↔ C-03).

Uso:
  FABPILOT_CORREO=tecnico@demo.fabpilot.mx FABPILOT_CLAVE=... \
    python3 pruebas/render/verificar_api.py [--causa "marcador"]

Solo hace GET y POST /auth/token/. No crea, edita ni borra nada.
Imprime un JSON con los recuentos que debe mostrar la app.
"""
import argparse
import json
import os
import urllib.request

BASE = os.environ.get("FABPILOT_API", "https://fabpilot-demo.onrender.com/api/v1")


def llamar(ruta, token=None, datos=None):
    cabeceras = {"Content-Type": "application/json"}
    if token:
        cabeceras["Authorization"] = "Bearer " + token
    cuerpo = json.dumps(datos).encode() if datos is not None else None
    metodo = "POST" if datos is not None else "GET"
    peticion = urllib.request.Request(BASE + ruta, data=cuerpo, headers=cabeceras, method=metodo)
    with urllib.request.urlopen(peticion, timeout=90) as respuesta:
        return json.load(respuesta)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--causa", default="", help="texto a buscar entre los paros (marcador de la prueba)")
    args = ap.parse_args()
    correo, clave = os.environ.get("FABPILOT_CORREO"), os.environ.get("FABPILOT_CLAVE")
    if not correo or not clave:
        raise SystemExit("Faltan FABPILOT_CORREO y FABPILOT_CLAVE (no se versionan).")

    token = llamar("/auth/token/", datos={"email": correo, "password": clave})["access"]
    perfiles = {}
    for ruta in ("/maquinas/", "/paros/", "/alertas/", "/borradores/",
                 "/bitacora/", "/componentes/", "/notificaciones/"):
        try:
            respuesta = llamar(ruta, token)
            if isinstance(respuesta, dict) and "paros" in respuesta:
                perfiles[ruta] = {"total": respuesta["total"], "paros": respuesta["paros"]}
            elif isinstance(respuesta, list):
                perfiles[ruta] = {"total": len(respuesta), "items": respuesta}
            elif isinstance(respuesta, dict) and "count" in respuesta and "results" in respuesta:
                # DT-64: las listas de C-03 llegan paginadas ({count, results}); la app acepta ambas formas.
                perfiles[ruta] = {"total": respuesta["count"], "items": respuesta["results"]}
            else:
                perfiles[ruta] = respuesta
        except urllib.error.HTTPError as error:
            perfiles[ruta] = {"http": error.code}

    paros = perfiles.get("/paros/", {}).get("paros") or perfiles.get("/paros/", {}).get("items", [])
    encontrados = [p for p in paros if args.causa and args.causa in str(p.get("causa", ""))]
    resumen = {
        "correo": correo,
        "maquinas": perfiles["/maquinas/"]["total"],
        "alertas": perfiles["/alertas/"]["total"],
        "paros": perfiles["/paros/"]["total"],
        "borradores": perfiles["/borradores/"].get("total"),
        "bitacora": perfiles["/bitacora/"].get("total"),
        "componentes": perfiles["/componentes/"]["total"],
        "notificaciones": perfiles["/notificaciones/"]["total"],
        "paros_con_marcador": [{"id": p["id"], "fin": p["fin"]} for p in encontrados],
        "perfiles_de_roles": {
            "/borradores/": perfiles["/borradores/"].get("http", 200),
            "/bitacora/": perfiles["/bitacora/"].get("http", 200),
        },
    }
    print(json.dumps(resumen, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
