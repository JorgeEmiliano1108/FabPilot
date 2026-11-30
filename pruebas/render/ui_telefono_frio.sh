#!/bin/bash
# Bucle HITL para reproducir el arranque en frío de Render desde el teléfono.
# A diferencia de ui_telefono.sh, NO precalienta /api/v1/salud: ahí está el bug que se persigue.
# Deja el servicio sin peticiones >=15 min antes de ejecutar para que Render Free duerma.
#
# Credenciales SOLO por entorno (nunca versionadas):
#   FABPILOT_CORREO=admin@demo.fabpilot.mx FABPILOT_CLAVE=... bash pruebas/render/ui_telefono_frio.sh
# Opciones: --dispositivo <id>
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
dispositivo="${FABPILOT_DISPOSITIVO:-ZY22FWT7TP}"
paquete="mx.fabpilot.mantenimiento_predictivo"
while [ $# -gt 0 ]; do
  case "$1" in
    --dispositivo) dispositivo="${2:?}"; shift ;;
    -h|--ayuda) sed -n '2,8p' "$0"; exit 0 ;;
    *) echo "opción desconocida: $1" >&2; exit 2 ;;
  esac
  shift
done
: "${FABPILOT_CORREO:?Falta FABPILOT_CORREO}"
: "${FABPILOT_CLAVE:?Falta FABPILOT_CLAVE}"

adb -s "$dispositivo" get-state >/dev/null 2>&1 || { echo "Dispositivo $dispositivo no disponible" >&2; exit 1; }
tam=$(adb -s "$dispositivo" shell wm size | awk '{print $3}')
[ "$tam" = "1080x2400" ] || { echo "Coordenadas fijas: se espera 1080x2400, hay $tam" >&2; exit 1; }

salida="/tmp/opencode/ui-render/frio-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$salida"
decir(){ echo "=== $1"; }

decir "0. Reloj del teléfono (un desfase rompe TLS)"
adb -s "$dispositivo" shell date | tee "$salida/00_reloj.txt"

decir "1. URL compilada en el APK instalado"
ruta_apk=$(adb -s "$dispositivo" shell pm path "$paquete" | head -1 | cut -d: -f2)
if [ -n "$ruta_apk" ]; then
  adb -s "$dispositivo" pull "$ruta_apk" "$salida/instalado.apk" >/dev/null 2>&1
  unzip -p "$salida/instalado.apk" 'lib/*/libapp.so' 2>/dev/null | strings | grep -aoE 'https?://[a-zA-Z0-9._-]+\.onrender\.com' | sort -u | tee "$salida/01_url.txt"
else
  echo "No se encontró el paquete $paquete" | tee "$salida/01_url.txt"
fi

decir "2. Acceso SIN precalentar (el cliente reintenta una vez con 90 s de margen)"
adb -s "$dispositivo" logcat -c
adb -s "$dispositivo" shell monkey -p "$paquete" -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1
sleep 5
adb -s "$dispositivo" exec-out screencap -p > "$salida/02_pantalla_inicial.png"
adb -s "$dispositivo" shell input tap 300 560
adb -s "$dispositivo" shell input text "$FABPILOT_CORREO"
adb -s "$dispositivo" shell input keyevent 4
sleep 1
adb -s "$dispositivo" shell input tap 300 780
adb -s "$dispositivo" shell input text "$FABPILOT_CLAVE"
adb -s "$dispositivo" shell input keyevent 4
sleep 1
inicio=$(date +%s)
adb -s "$dispositivo" shell input tap 540 2210
# Margen para los dos intentos (10 s + 90 s) más la carga del perfil.
sleep 110
fin=$(date +%s)
echo "Transcurrido desde «Iniciar sesión»: $((fin-inicio)) s" | tee "$salida/03_tiempo.txt"
adb -s "$dispositivo" exec-out screencap -p > "$salida/04_resultado.png"
adb -s "$dispositivo" logcat -d -v time | grep -iE "$paquete|Timeout|Handshake|SocketException" > "$salida/05_logcat.txt" || true

decir "3. Salud del servicio tras el intento (ya despierto)"
curl -sS -m 30 -o "$salida/06_salud.json" -w 'HTTP %{http_code} en %{time_total} s\n' https://fabpilot-demo.onrender.com/api/v1/salud

decir "4. Reintento inmediato con el servicio ya despierto"
adb -s "$dispositivo" shell input tap 540 2210
sleep 12
adb -s "$dispositivo" exec-out screencap -p > "$salida/07_reintento.png"

decir "Evidencia: $salida"
