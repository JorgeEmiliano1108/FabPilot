#!/bin/bash
# Feedback loop determinista (skills-main/diagnose): mismo handshake que hace la app.
# Uso: FABPILOT_HOST=10.42.0.1 infra/scripts/verificar-host.sh
set -euo pipefail

raiz=$(cd "$(dirname "$0")/../.." && pwd)
host=${FABPILOT_HOST:-10.42.0.1}
ca="$raiz/app/android/app/src/main/res/raw/fabpilot_ca.crt"

[ -f "$ca" ] || { echo "FALTA CA pública: $ca" >&2; exit 1; }

echo "CA fingerprints:"
openssl x509 -in "$ca" -noout -fingerprint -sha256 | cut -d= -f2

# Handshake HTTPS con validación de certificado: si SAN no incluye $host, curl falla.
for ruta in /salud /api/v1/salud; do
  codigo=$(curl -sS --cacert "$ca" -H 'Host: django' -o /dev/null -w '%{http_code}' \
    --max-time 8 "https://$host:8443$ruta") || {
      echo "FALLO TLS/HTTP en $ruta (host=$host)" >&2
      exit 1
    }
  echo "$ruta -> $codigo"
  [ "$codigo" = "200" ] || { echo "FALLO: $ruta" >&2; exit 1; }
done

echo "OK: host=$host verificado con CA fijada y Host canónico"
