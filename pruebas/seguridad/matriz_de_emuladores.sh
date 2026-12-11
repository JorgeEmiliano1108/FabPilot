#!/bin/bash
# La matriz de Android real (API 24/30/34/36) vive en un flujo MANUAL (D-4, DT-84 cerrada el
# 2026-12-10 con las cuatro APIs en verde): se mantiene manual a propósito para no sumar ocho
# minutos de emuladores a cada PR. Esta prueba comprueba lo que sí se puede verificar sin
# emulador: que siga siendo manual, que cubra las cuatro APIs, que use la misma versión de
# Flutter que ci.yml (los goldens dependen de ella) y que no afloje la seguridad.
# EMULADORES_YML existe solo para probar que esta prueba detecta errores.
# Uso: pruebas/seguridad/matriz_de_emuladores.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
flujo="${EMULADORES_YML:-$raiz/.github/workflows/app-emuladores.yml}"
fallos=0; ok(){ echo "OK     $1"; }; mal(){ echo "FALLA  $1"; fallos=$((fallos + 1)); }

[ -f "$flujo" ] || { echo "FALLA  no existe $flujo"; exit 1; }

grep -q 'workflow_dispatch:' "$flujo" && ok "se puede disparar a mano" || mal "sin workflow_dispatch"
if grep -qE '^  (push|pull_request):' "$flujo"; then
  mal "corre en push o PR: un flujo sin validar rompería el CI"
else
  ok "es manual: no frena el CI de cada PR"
fi
for api in 24 30 34 36; do
  grep -qE "api: $api\b" "$flujo" && ok "API $api en la matriz" || mal "falta API $api (minSdk es 24)"
done
grep -q 'flutter-version: 3.47.4' "$flujo" && ok "misma versión de Flutter que ci.yml" || mal "Flutter no está fijado a 3.47.4 (los goldens cambiarían)"
grep -q 'timeout-minutes:' "$flujo" && ok "tiene tiempo límite" || mal "sin timeout-minutes"
grep -q 'persist-credentials: false' "$flujo" && ok "checkout sin credenciales" || mal "checkout con credenciales"
grep -q 'fail-fast: false' "$flujo" && ok "una API que falla no oculta las demás" || mal "fail-fast activo: una API caída esconde el resto"
grep -q 'flutter test integration_test' "$flujo" && ok "corre toda la carpeta de integración" || mal "no corre las pruebas de integración"
compgen -G "$raiz/app/integration_test/*_test.dart" >/dev/null && ok "hay pruebas de integración que correr" || mal "no hay pruebas en app/integration_test"

# Autoprueba: un flujo que también corre en PR, o al que le falta una API, debe detectarse.
if [ -z "${EMULADORES_YML:-}" ]; then
  falso=$(mktemp)
  sed 's/^on:/on:\n  pull_request:/' "$flujo" > "$falso"
  if EMULADORES_YML="$falso" "$0" >/dev/null 2>&1; then mal "no detecta un flujo que corre en PR"; else ok "detecta un flujo que corre en PR"; fi
  sed 's/api: 36/api: 35/' "$flujo" > "$falso"
  if EMULADORES_YML="$falso" "$0" >/dev/null 2>&1; then mal "no detecta una API que falta"; else ok "detecta una API que falta"; fi
  rm -f "$falso"
fi

if [ "$fallos" -eq 0 ]; then echo "matriz de emuladores: todo en orden"; else echo "matriz de emuladores: $fallos fallo(s)"; exit 1; fi
