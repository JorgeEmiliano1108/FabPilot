#!/bin/bash
# Orquestación de UI en el móvil con controles localizados por uiautomator (sin coordenadas fijas).
# Uso: FABPILOT_CORREO=... FABPILOT_CLAVE=... bash pruebas/render/ui_telefono_robusto.sh
# Comandos de logs: adb -s ZY22FWT7TP logcat -v time -s flutter:I
#                   adb -s ZY22FWT7TP logcat -d -v time | grep -iE 'fabpilot|dio|401|403|429'
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
disp="ZY22FWT7TP"
: "${FABPILOT_CORREO:?Falta FABPILOT_CORREO}"
: "${FABPILOT_CLAVE:?Falta FABPILOT_CLAVE}"
adb -s "$disp" get-state >/dev/null || { echo "Dispositivo no disponible"; exit 1; }
adb -s "$disp" shell settings put system accelerometer_rotation 0
adb -s "$disp" shell settings put system user_rotation 0
salida="/tmp/opencode/ui-render/robusto-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$salida"
centro(){ python3 "$raiz/pruebas/render/centro_ui.py" "$@"; }
tap(){ read -r x y <<< "$(centro "$@")"; adb -s "$disp" shell input tap "$x" "$y"; }

adb -s "$disp" shell pm clear mx.fabpilot.mantenimiento_predictivo >/dev/null
adb -s "$disp" logcat -c
adb -s "$disp" shell monkey -p mx.fabpilot.mantenimiento_predictivo -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1
sleep 4
adb -s "$disp" exec-out screencap -p > "$salida/01_login.png"

echo "=== acceso con ${FABPILOT_CORREO}"
tap --edit 1; adb -s "$disp" shell input text "$FABPILOT_CORREO"; adb -s "$disp" shell input keyevent 4
sleep 1
tap --edit 2; adb -s "$disp" shell input text "$FABPILOT_CLAVE"; adb -s "$disp" shell input keyevent 4
sleep 1
tap --desc 'Iniciar sesión'
sleep 12
adb -s "$disp" exec-out screencap -p > "$salida/02_tras_acceso.png"
adb -s "$disp" exec-out uiautomator dump /dev/tty 2>/dev/null > "$salida/03_arbol.xml"

if grep -q 'Iniciar sesión' "$salida/03_arbol.xml"; then
  echo "FALLA  sigue en la pantalla de acceso (credencial rechazada o cuenta bloqueada)"
  adb -s "$disp" logcat -d -v time | grep -iE 'fabpilot|flutter|401|403|429|dio' | tail -30
  echo "Evidencia: $salida"
  exit 1
fi
echo "OK     acceso desde la app"
echo "Evidencia: $salida"
