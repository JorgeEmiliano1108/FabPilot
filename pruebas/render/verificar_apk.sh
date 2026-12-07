#!/bin/bash
# Guard de artefacto antes de probar en el teléfono.
#
# Un APK release compilado sin --dart-define=API_URL lleva la base vacía: `ClienteApi`
# falla cerrado al construir el proveedor y el acceso muestra el mensaje genérico
# ("No pudimos iniciar sesión"), sin emitir ni una petición de red. Desde el teléfono
# parece un fallo de credenciales y se pierden horas mirando Render.
#
# Uso: pruebas/render/verificar_apk.sh [APK] [URL_ESPERADA]
#   APK           por defecto app/build/app/outputs/flutter-apk/app-release.apk
#   URL_ESPERADA  por defecto https://fabpilot-demo.onrender.com
set -euo pipefail

raiz="$(cd "$(dirname "$0")/../.." && pwd)"
apk="${1:-$raiz/app/build/app/outputs/flutter-apk/app-release.apk}"
url="${2:-https://fabpilot-demo.onrender.com}"
url="${url%/}"

[ -f "$apk" ] || { echo "FALLO: no existe el APK: $apk" >&2; exit 1; }

temporal=$(mktemp)
trap 'rm -f "$temporal"' EXIT

# libapp.so es donde el AOT deja la constante `urlDelProxy`. Se usa arm64 (el ABI del teléfono);
# todas las ABIs comparten el mismo código Dart.
unzip -p "$apk" lib/arm64-v8a/libapp.so > "$temporal" 2>/dev/null || {
  echo "FALLO: $apk no trae lib/arm64-v8a/libapp.so; ¿es un APK de Flutter?" >&2
  exit 1
}

if grep -a -q -F "$url" "$temporal"; then
  echo "OK: el APK lleva API_URL=$url"
  exit 0
fi

{
  echo "FALLO: el APK NO contiene $url."
  echo "Se compiló sin --dart-define=API_URL: toda petición falla antes de salir del teléfono"
  echo "y la app solo muestra 'No pudimos iniciar sesión. Inténtalo de nuevo.'."
  echo "Recompila con:"
  echo "  cd app && flutter build apk --release --dart-define=API_URL=$url"
} >&2
exit 1
