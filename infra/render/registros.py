#!/usr/bin/env python3
"""Muestra el estado y los registros del último despliegue en Render. Solo lee.

La clave se lee de un archivo fuera del repositorio (por omisión `~/.config/fabpilot/render_api_key`), con permisos 600. Créala en
Render (Account Settings → API keys) con permiso de solo lectura. No se usa en el CI: el repositorio es público y sus registros también.
"""
import json
import os
import pathlib
import re
import stat
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.render.com/v1"
SERVICIO = "srv-dc4v94k9v7es738i8bjg"  # fabpilot-demo
SECRETOS = [
    # `[ ]` evita que el escaneo de claves versionadas tome este patrón por una clave.
    (re.compile(r"-----BEGIN [^-]*PRIVATE[ ]KEY-----.*?(-----END [^-]*PRIVATE[ ]KEY-----|$)", re.S), "[clave privada]"),
    (re.compile(r"(://[^/\s:@]+:)[^@\s]+@"), r"\1[oculto]@"),
    (re.compile(r"(?i)(bearer\s+)\S+"), r"\1[oculto]"),
    (re.compile(r"(?i)([A-Z_]*(?:CLAVE|KEY|PASSWORD|SECRET|TOKEN)[A-Z_]*\s*[=:]\s*)\S+"), r"\1[oculto]"),
    (re.compile(r"nvapi-[\w-]+|eyJ[\w-]+\.[\w-]+\.[\w-]+|rnd_\w+"), "[oculto]"),
]


def ocultar(texto: str) -> str:
    for patron, reemplazo in SECRETOS:
        texto = patron.sub(reemplazo, texto)
    return texto


def informe(pedir, servicio: str) -> str:
    duenio = pedir(f"/services/{servicio}")["ownerId"]
    despliegue = pedir(f"/services/{servicio}/deploys", {"limit": 1})[0]["deploy"]
    filtro = {"ownerId": duenio, "resource": servicio, "startTime": despliegue["createdAt"], "direction": "backward", "limit": 100}
    if despliegue.get("finishedAt"):
        filtro["endTime"] = despliegue["finishedAt"]
    lineas = pedir("/logs", filtro)["logs"]
    cabecera = f"{despliegue['id']} · {despliegue['status']} · {(despliegue.get('commit') or {}).get('id', '')[:7]}"
    return "\n".join([cabecera, *(ocultar(f"{x['timestamp']} {x['message']}") for x in reversed(lineas))])


def leer_clave() -> str:
    archivo = pathlib.Path(os.environ.get("RENDER_API_KEY_FILE", "~/.config/fabpilot/render_api_key")).expanduser()
    if not archivo.is_file():
        sys.exit(f"Falta la clave de Render en {archivo}")
    if stat.S_IMODE(archivo.stat().st_mode) & 0o077:
        sys.exit(f"{archivo} es legible por otros: chmod 600 {archivo}")
    return archivo.read_text().strip()


def main() -> None:
    clave = leer_clave()

    def pedir(camino, parametros=None):
        url = API + camino + ("?" + urllib.parse.urlencode(parametros) if parametros else "")
        peticion = urllib.request.Request(url, headers={"Authorization": f"Bearer {clave}", "Accept": "application/json"})
        try:
            with urllib.request.urlopen(peticion, timeout=30) as respuesta:
                return json.load(respuesta)
        except urllib.error.HTTPError as error:
            sys.exit(f"Render respondió {error.code} en {camino}")

    print(informe(pedir, SERVICIO))


if __name__ == "__main__":
    main()
