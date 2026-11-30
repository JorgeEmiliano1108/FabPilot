#!/bin/bash
# Consulta de logs del teléfono durante una prueba de interfaz (ADB, solo lectura).
# Uso: bash pruebas/render/logs_telefono.sh [minutos]
set -uo pipefail
disp="${FABPILOT_DISPOSITIVO:-ZY22FWT7TP}"
min="${1:-5}"
pkg="mx.fabpilot.mantenimiento_predictivo"

echo "=== logs de la app (últimos ${min} min, etiquetas útiles) ==="
adb -s "$disp" logcat -d -v time -t "$((min * 60))" | grep -E "($pkg|flutter|DioException|Unauthorized|403|429|X-Request-ID)" | tail -60

echo "=== activity / foco actual ==="
adb -s "$disp" shell dumpsys activity activities | grep -m2 'mResumedActivity\|topResumedActivity'

echo "=== red reverse activa ==="
adb -s "$disp" reverse --list

echo "=== comandos sueltos ==="
echo "adb -s $disp logcat -c"
echo "adb -s $disp logcat -v time -s flutter:I"
echo "adb -s $disp logcat -d -v time | grep -iE 'fabpilot|dio|401|403|429'"
echo "adb -s $disp exec-out uiautomator dump /dev/tty | head -c 2000"
