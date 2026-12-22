#!/bin/bash
# En un Quadlet la última `Environment=` gana: una variable repetida hace que editar la primera no tenga efecto.
# Uso: pruebas/seguridad/quadlet_sin_repetidos.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
source "$raiz/pruebas/lib/comun.sh"
for f in "$raiz"/infra/quadlet/*.container; do
  repetidas=$(sed -n 's/^Environment=\([A-Z0-9_]*\)=.*/\1/p' "$f" | sort | uniq -d | tr '\n' ' ')
  [ -z "$repetidas" ] || mal "$(basename "$f") repite: $repetidas"
done
[ "$fallos" -eq 0 ] && ok "ningún Quadlet repite una variable de entorno" || exit 1
