#!/bin/bash
# Compila el APK release contra el proxy C-02 y verifica el artefacto antes de distribuirlo.
#
# Nunca compiles a mano: sin --dart-define=API_URL el APK arranca, pero el acceso falla
# en el teléfono sin emitir una sola petición (2026-12-06). Este script exige la URL y
# pasa el guard `verificar_apk.sh`, que lee la constante embebida en libapp.so.
#
# Uso: pruebas/render/construir_apk.sh [URL]
#   URL por defecto https://fabpilot-demo.onrender.com
set -euo pipefail

raiz="$(cd "$(dirname "$0")/../.." && pwd)"
url="${1:-https://fabpilot-demo.onrender.com}"
url="${url%/}"

[ -f "$raiz/app/android/key.properties" ] || {
  echo "Falta app/android/key.properties (fuera del repo): el release exige firma propia (RNF-09)." >&2
  exit 1
}

echo "Compilando APK release con API_URL=$url"
(cd "$raiz/app" && flutter build apk --release --dart-define=API_URL="$url")

"$raiz/pruebas/render/verificar_apk.sh" \
  "$raiz/app/build/app/outputs/flutter-apk/app-release.apk" "$url"

echo "Listo: app/build/app/outputs/flutter-apk/app-release.apk"
