#!/bin/bash
# API4:2023 / DT-10: sin límites, una petición costosa puede tumbar el host. Los valores son [Supuesto].
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
fallos=0
for unidad in "$raiz"/infra/quadlet/*.container; do
  for clave in MemoryMax TasksMax; do
    if grep -q "^$clave=" "$unidad"; then :; else
      echo "FALLA  $(basename "$unidad"): falta $clave"; fallos=$((fallos + 1));
    fi
  done
done
if grep -q -- '--timeout' "$raiz/infra/render/entrypoint.sh"; then :; else
  echo "FALLA  gunicorn no declara --timeout"; fallos=$((fallos + 1));
fi
if [ "$fallos" -eq 0 ]; then echo "límites de recursos: todo en orden"; else echo "límites de recursos: $fallos fallo(s)"; exit 1; fi
