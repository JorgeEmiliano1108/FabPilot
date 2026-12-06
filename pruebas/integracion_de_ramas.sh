#!/bin/bash
# Fase 0 (WP-01): `main` debe contener la app auditada y la rama de observabilidad.
# Comprueba ancestry, no longitud: una rama integrada es ancestro de main.
# No toca tu pila. Uso: pruebas/integracion_de_ramas.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/.." && pwd)"
fallos=0
ok(){ echo "OK     $1"; }
mal(){ echo "FALLA  $1"; fallos=$((fallos + 1)); }

for rama in area/app area/observabilidad; do
  if git -C "$raiz" merge-base --is-ancestor "$rama" main 2>/dev/null; then
    ok "$rama está integrada en main"
  else
    mal "$rama no está integrada en main"
  fi
done

if [ "$fallos" -eq 0 ]; then echo "integración de ramas: todo en orden"; else echo "integración de ramas: $fallos fallo(s)"; exit 1; fi
