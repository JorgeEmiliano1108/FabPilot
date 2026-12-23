#!/bin/bash
# Congelación de contratos (D-4, H-4). Falla si un OpenAPI cambió sin actualizar
# docs/contratos/CONGELADOS.md en el mismo commit. Modo --actualizar reescribe el
# manifiesto; úsalo solo dentro del commit que cambia el contrato.
set -euo pipefail

raiz=$(cd "$(dirname "$0")/.." && pwd)
manifest="$raiz/docs/contratos/CONGELADOS.md"
archivos=(
  docs/contratos/nucleo.openapi.yaml
  docs/contratos/ms-agentes.openapi.json
  docs/contratos/ms-conocimiento.openapi.json
  docs/contratos/ms-prediccion.openapi.json
  docs/contratos/ms-telemetria.openapi.json
)

if [ "${1:-}" = "--actualizar" ]; then
  {
    echo '# Contratos OpenAPI congelados (T0, 2026-11-23)'
    echo
    echo 'Los cuatro contratos de T0 y el de `ms-conocimiento` (DT-124, 2026-12-22) quedan congelados. Cuando un cambio de T2, T15, T16 o T17 modifique un contrato, se actualiza el OpenAPI y este archivo **en el mismo commit**. `pruebas/contratos_congelados.sh` verifica los hashes y falla si hay deriva.'
    echo
    echo '| Archivo | SHA-256 |'
    echo '|---|---|'
    for f in "${archivos[@]}"; do
      printf '| `%s` | `%s` |\n' "$f" "$(sha256sum "$raiz/$f" | cut -d' ' -f1)"
    done
  } > "$manifest"
  echo "manifiesto actualizado: $manifest"
  exit 0
fi

fallo=0
for f in "${archivos[@]}"; do
  esperado=$(grep -F "\`$f\`" "$manifest" | sed -E 's/.*`([0-9a-f]{64})`.*/\1/')
  real=$(sha256sum "$raiz/$f" | cut -d' ' -f1)
  if [ "$esperado" != "$real" ]; then
    echo "FALLO: $f cambió sin actualizar CONGELADOS.md" >&2
    echo "  esperado: ${esperado:-(sin entrada)}" >&2
    echo "  real:     $real" >&2
    fallo=1
  fi
done

if [ "$fallo" -eq 0 ]; then
  echo "OK: ${#archivos[@]} contratos congelados sin deriva"
fi
exit "$fallo"
