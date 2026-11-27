#!/bin/bash
# Verificación posterior al deploy (ADR 0040). Uso: infra/render/verificar.sh [URL]
# Comprueba TLS y el único endpoint público del núcleo: /api/v1/salud.
# /salud pertenece al proxy C-02 y NO existe en el contenedor de Render.
set -euo pipefail
url="${1:-https://fabpilot-demo.onrender.com}"

echo "URL: $url"

echo "--- TLS ---"
echo | openssl s_client -connect "${url#https://}:443" -servername "${url#https://}" 2>/dev/null \
  | openssl x509 -noout -issuer -subject -dates

# El plan Free duerme tras 15 min: la primera petición puede tardar ~1 min (ADR 0040).
echo "--- /api/v1/salud ---"
respuesta=$(curl -fsS --max-time 90 "$url/api/v1/salud")
echo "$respuesta"
echo "$respuesta" | grep -q '"estado"[[:space:]]*:[[:space:]]*"ok"' || {
  echo "FALLO: /api/v1/salud no devolvió estado=ok" >&2
  exit 1
}

echo "OK: endpoint público responde por HTTPS"
