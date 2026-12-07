#!/bin/bash
# Orquestación de pruebas UI en el teléfono contra Render (no contra la pila local).
# El APK instalado es la del despliegue; NO se instala una build nueva.
# Credenciales SOLO por entorno (never versionadas):
#   FABPILOT_CORREO=admin@demo.fabpilot.mx FABPILOT_CLAVE=... bash pruebas/render/ui_telefono.sh
# Opciones: --dispositivo <id> | --instalar | --registrar | --sin-limpiar
# "--registrar" crea UN paro desde la app con marcador de prueba y lo verifica por API.
#              Solo válido con un R-04 (el R-01 aterriza en Máquinas, no en Paros).
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
dispositivo="ZY22FWT7TP"; registrar=0; limpiar=1; instalar=0
while [ $# -gt 0 ]; do
  case "$1" in
    --dispositivo) dispositivo="${2:?}"; shift ;;
    --instalar) instalar=1 ;;
    --registrar) registrar=1 ;;
    --sin-limpiar) limpiar=0 ;;
    -h|--ayuda) sed -n '2,7p' "$0"; exit 0 ;;
    *) echo "opción desconocida: $1" >&2; exit 2 ;;
  esac
  shift
done
: "${FABPILOT_CORREO:?Falta FABPILOT_CORREO}"
: "${FABPILOT_CLAVE:?Falta FABPILOT_CLAVE}"

adb -s "$dispositivo" get-state >/dev/null 2>&1 || { echo "Dispositivo $dispositivo no disponible" >&2; exit 1; }
tam=$(adb -s "$dispositivo" shell wm size | awk '{print $3}')
[ "$tam" = "1080x2400" ] || { echo "Coordenadas fijas: se espera 1080x2400, hay $tam" >&2; exit 1; }

salida="/tmp/opencode/ui-render/evidencia-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$salida"
api="python3 $raiz/pruebas/render/verificar_api.py"
decir(){ echo "=== $1"; }

decir "0. Render /salud"
# El plan Free duerme: el primer arranque puede tardar ~90 s (ADR 0040). 180 s de margen.
curl -sS -m 180 -o /dev/null -w 'HTTP %{http_code}\n' https://fabpilot-demo.onrender.com/api/v1/salud

decir "1. Estado ANTES (solo lectura)"
$api | tee "$salida/00_antes.json"

if [ "$instalar" = 1 ]; then
  apk="$raiz/app/build/app/outputs/flutter-apk/app-release.apk"
  [ -f "$apk" ] || { echo "Falta $apk: compila primero con flutter build apk --release" >&2; exit 1; }
  # Un APK sin API_URL falla en el primer acceso y parece un fallo de credenciales.
  "$raiz/pruebas/render/verificar_apk.sh" "$apk" || {
    echo "No se instala un APK sin API_URL." >&2
    exit 1
  }
  adb -s "$dispositivo" install -r "$apk" >/dev/null || { echo "No se pudo instalar la APK" >&2; exit 1; }
fi
if [ "$limpiar" = 1 ]; then
  adb -s "$dispositivo" shell pm clear mx.fabpilot.mantenimiento_predictivo >/dev/null
fi
adb -s "$dispositivo" logcat -c
adb -s "$dispositivo" shell monkey -p mx.fabpilot.mantenimiento_predictivo -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1
sleep 5
adb -s "$dispositivo" exec-out screencap -p > "$salida/01_acceso.png"

decir "2. Acceso desde la app con el rol indicado"
adb -s "$dispositivo" shell input tap 300 560
adb -s "$dispositivo" shell input text "$FABPILOT_CORREO"
# El teclado desplaza los campos: ocúltalo antes de tocar la contraseña (si no, el texto cae en el correo).
adb -s "$dispositivo" shell input keyevent 4
sleep 1
adb -s "$dispositivo" shell input tap 300 780
adb -s "$dispositivo" shell input text "$FABPILOT_CLAVE"
adb -s "$dispositivo" shell input keyevent 4
sleep 1
adb -s "$dispositivo" shell input tap 540 2210
sleep 12
adb -s "$dispositivo" exec-out screencap -p > "$salida/02_despues_de_acceso.png"

if [ "$registrar" = 1 ]; then
  decir "3. Registrar paro desde la app (marcador E2E)"
  marcador="Prueba E2E $(date +%d%b-%H%M)"
  adb -s "$dispositivo" shell input tap 540 1990   # Registrar paro de línea
  sleep 2
  adb -s "$dispositivo" shell input tap 540 400    # selector de máquina
  sleep 1
  adb -s "$dispositivo" shell input tap 200 1470   # primera máquina de la lista
  sleep 1
  adb -s "$dispositivo" shell input tap 300 810    # causa
  adb -s "$dispositivo" shell input text "${marcador// /%s}"
  adb -s "$dispositivo" shell input keyevent 4
  sleep 1
  adb -s "$dispositivo" shell input tap 540 1790   # registrar
  sleep 12
  adb -s "$dispositivo" exec-out screencap -p > "$salida/03_paro_registrado.png"
  decir "4. Estado DESPUÉS (verificación del marcador en Render)"
  $api --causa "$marcador" | tee "$salida/04_despues.json"
fi

adb -s "$dispositivo" logcat -d -v time > "$salida/05_logcat.txt"
decir "Evidencia: $salida"
