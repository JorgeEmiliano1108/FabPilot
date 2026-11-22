#!/bin/bash
# Genera el contrato OpenAPI de C-04, C-05 y C-06 a docs/contratos/ (el esquema NO se publica por el proxy: API9:2023).
# Monta la app con dependencias vacías: solo se leen las rutas, sin red, BD ni secretos.
set -euo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"; mkdir -p "$raiz/docs/contratos"
programa='
import inspect, json, sys
from importlib import import_module
montar = import_module(sys.argv[1] + ".arranque.principal").montar
# DT-81: argumentos por nombre; un cambio de firma no debe generar un contrato inválido en silencio.
firma = inspect.signature(montar)
kwargs = {nombre: ({} if param.name == "claves" else None) for nombre, param in firma.parameters.items()}
print(json.dumps(montar(**kwargs).openapi(), ensure_ascii=False, indent=2, sort_keys=True))
'
for s in telemetria prediccion agentes; do
  salida="$raiz/docs/contratos/ms-$s.openapi.json"
  podman run --rm --network=none "localhost/fabpilot-ms-$s:dev" python -c "$programa" "ms_$s" > "$salida.tmp"
  mv "$salida.tmp" "$salida"
  echo "docs/contratos/ms-$s.openapi.json ($(wc -l < "$salida") líneas)"
done
