#!/bin/bash
# P-U06 (RNF-02): el contrato de import-linter DEBE fallar si el dominio importa un framework.
# Prueba negativa: en una copia dentro del contenedor (el repo no se toca) agrega al dominio una
# importación prohibida y exige que `lint-imports` termine distinto de 0 y reporte el contrato roto.
# Uso: pruebas/arquitectura/p_u06_importacion_prohibida.sh ms-telemetria
set -uo pipefail
srv="$1"
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
podman build -q --target pruebas -t "localhost/fabpilot-$srv-pruebas:dev" "$raiz/servicios/$srv" >/dev/null || exit 2
salida=$(podman run --rm "localhost/fabpilot-$srv-pruebas:dev" sh -c '
  set -e
  paquete=$(basename "$(ls -d /app/src/*/ | head -n1)"); copia=$(mktemp -d)
  cp -r /app/src /app/pyproject.toml "$copia"/
  echo "import fastapi  # P-U06: importacion prohibida a proposito" > "$copia/src/$paquete/dominio/prohibido_p_u06.py"
  cd "$copia"; set +e
  PYTHONPATH="$copia/src" lint-imports; echo "CODIGO=$?"')
codigo=$(printf '%s\n' "$salida" | sed -n 's/^CODIGO=//p')
if [ "$codigo" != "0" ] && [ -n "$codigo" ] && printf '%s' "$salida" | grep -q "BROKEN"; then
  echo "P-U06 $srv: el linter falló ante la importación prohibida (código $codigo) -> OK"
else
  printf '%s\n' "$salida" | tail -15
  echo "P-U06 $srv: el linter NO detectó la importación prohibida -> FALLA"; exit 1
fi
