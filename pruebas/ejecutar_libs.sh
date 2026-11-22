#!/bin/bash
# Corre las pruebas de las librerías compartidas en libs/ (S2/S3). Cada librería es un proyecto uv con su propia imagen de pruebas, como
# los servicios. Uso: pruebas/ejecutar_libs.sh [args de pytest]
set -euo pipefail
raiz="$(cd "$(dirname "$0")/.." && pwd)"
encontradas=0
for dir in "$raiz"/libs/*/; do
  [ -f "$dir/pyproject.toml" ] || continue
  encontradas=$((encontradas + 1))
  nombre=$(basename "$dir")
  echo "== $nombre"
  podman build -q --target pruebas -t "localhost/fabpilot-$nombre-pruebas:dev" -f "$dir/Containerfile" "$raiz/libs" >/dev/null
  podman run --rm "localhost/fabpilot-$nombre-pruebas:dev" pytest "$@"
done
[ "$encontradas" -gt 0 ] || { echo "FALLA  no hay librerías en libs/*/pyproject.toml"; exit 1; }
