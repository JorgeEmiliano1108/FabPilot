#!/bin/bash
# Pruebas de integración de la app en un dispositivo/emulador Android (corte 0 del plan de pruebas).
# Es el mismo comando que usa .github/workflows/app-emuladores.yml, para que local y CI no se separen.
# Después de correr guarda el volcado completo de `logcat` en `SALIDA` (por defecto /tmp/opencode/integracion)
# y falla si hay excepciones de Flutter o secretos en las líneas de la app (pruebas/seguridad/logcat_limpio.sh).
#
# Uso:
#   pruebas/integracion.sh                         # primer dispositivo conectado, toda la carpeta
#   pruebas/integracion.sh emulator-5554           # dispositivo explícito
#   pruebas/integracion.sh emulator-5554 app/integration_test/app_auditoria_test.dart
#   SALIDA=/ruta/para/logcat pruebas/integracion.sh
#   FLUTTER=/ruta/a/flutter pruebas/integracion.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/.." && pwd)"
salida="${SALIDA:-/tmp/opencode/integracion}"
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
mkdir -p "$salida" || exit 1
volcado="$salida/logcat.txt"
adb -s "$dispositivo" logcat -c >/dev/null 2>&1 || true
cd "$raiz/app" || exit 1
timeout 20m "$flutter" test "${rutas[@]}" -d "$dispositivo"
estado=$?
timeout 60 adb -s "$dispositivo" logcat -d -v time > "$volcado" 2>/dev/null || true
if [ ! -s "$volcado" ]; then
  echo "FALLA  el volcado de logcat quedó vacío: no hay evidencia del dispositivo" >&2
  estado=1
elif ! "$raiz/pruebas/seguridad/logcat_limpio.sh" "$volcado"; then
  echo "FALLA  el logcat tiene hallazgos; volcado completo en $volcado" >&2
  estado=1
elif [ "$estado" -eq 0 ]; then
  echo "integración: todo en orden (logcat en $volcado)"
else
  echo "FALLA  integración (código $estado); logcat en $volcado" >&2
fi
exit "$estado"
