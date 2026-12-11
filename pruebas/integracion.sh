#!/bin/bash
# Pruebas de integración de la app en un dispositivo/emulador Android (corte 0 del plan de pruebas).
# Es el mismo comando que usa .github/workflows/app-emuladores.yml, para que local y CI no se separen.
#
# Uso:
#   pruebas/integracion.sh                         # primer dispositivo conectado, toda la carpeta
#   pruebas/integracion.sh emulator-5554           # dispositivo explícito
#   pruebas/integracion.sh emulator-5554 app/integration_test/app_auditoria_test.dart
#   FLUTTER=/ruta/a/flutter pruebas/integracion.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/.." && pwd)"
flutter="${FLUTTER:-$(command -v flutter || true)}"
if [ ! -x "$flutter" ]; then
  echo "FALLA  no encuentro Flutter. Define FLUTTER=/ruta/a/flutter/bin/flutter." >&2
  exit 1
fi
if ! command -v adb >/dev/null 2>&1; then
  echo "FALLA  no encuentro adb. Instala las platform-tools de Android." >&2
  exit 1
fi

dispositivo="${DISPOSITIVO:-${1:-}}"
if [ -n "${1:-}" ]; then shift; fi
if [ -z "$dispositivo" ]; then
  dispositivo=$(adb devices | awk 'NR > 1 && $2 == "device" { print $1; exit }')
fi
if [ -z "$dispositivo" ]; then
  echo "FALLA  no hay dispositivo conectado (adb devices vacío)." >&2
  echo "       Arranca un emulador o conecta el teléfono; luego repite." >&2
  exit 1
fi

rutas=("$@")
if [ ${#rutas[@]} -eq 0 ]; then rutas=(integration_test); fi

echo "Integración en $dispositivo: ${rutas[*]}"
cd "$raiz/app" || exit 1
if timeout 20m "$flutter" test "${rutas[@]}" -d "$dispositivo"; then
  echo "integración: todo en orden"
else
  estado=$?
  echo "FALLA  integración (código $estado). Últimas líneas del logcat:" >&2
  timeout 60 adb -s "$dispositivo" logcat -d -t 500 2>/dev/null | tail -80 >&2 || true
  exit "$estado"
fi
