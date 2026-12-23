#!/bin/bash
# Genera el contrato OpenAPI de C-04, C-05, C-06 y C-10 a docs/contratos/ (el esquema NO se publica por el proxy: API9:2023).
# Monta la app con dependencias vacías: solo se leen las rutas, sin red, BD ni secretos.
set -euo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"; mkdir -p "$raiz/docs/contratos"
programa='
import inspect, json, sys
from importlib import import_module
montar = import_module(sys.argv[1] + ".arranque.principal").montar
vacios = [None] * (len(inspect.signature(montar).parameters) - 1)
print(json.dumps(montar(*vacios, {}).openapi(), ensure_ascii=False, indent=2, sort_keys=True))
'
for s in telemetria prediccion agentes; do
  salida="$raiz/docs/contratos/ms-$s.openapi.json"
  podman run --rm --network=none "localhost/fabpilot-ms-$s:dev" python -c "$programa" "ms_$s" > "$salida.tmp"
  mv "$salida.tmp" "$salida"
  echo "docs/contratos/ms-$s.openapi.json ($(wc -l < "$salida") líneas)"
done
# C-10 no tiene `arranque.principal.montar`: su aplicación se crea con `crear_app(claves, repo)` (DT-124).
salida="$raiz/docs/contratos/ms-conocimiento.openapi.json"
podman run --rm --network=none localhost/fabpilot-ms-conocimiento:dev python -c '
import json
from ms_conocimiento.adaptadores.entrada.api import crear_app
print(json.dumps(crear_app({}, None).openapi(), ensure_ascii=False, indent=2, sort_keys=True))
' > "$salida.tmp"
mv "$salida.tmp" "$salida"
echo "docs/contratos/ms-conocimiento.openapi.json ($(wc -l < "$salida") líneas)"
