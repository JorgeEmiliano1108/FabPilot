#!/bin/bash
# DT-08: TLS servidor con CA local en todos los saltos internos. Ningún servicio escucha HTTP en la red `app`.
set -uo pipefail
raiz=$(cd "$(dirname "$0")/../.." && pwd)
fallo=0
ok(){ echo "OK     $1"; }; mal(){ echo "FALLA  $1"; fallo=$((fallo + 1)); }

declare -A SERVICIO=( [django]="django" [ms-agentes]="ms-agentes" [ms-conocimiento]="ms-conocimiento" \
                      [ms-ingesta]="ms-ingesta" [ms-prediccion]="ms-prediccion" [ms-telemetria]="ms-telemetria" \
                      [ms-prediccion-lote]="ms-prediccion" )
for u in "${!SERVICIO[@]}"; do
  f="$raiz/infra/quadlet/$u.container"
  [ -f "$f" ] || { mal "falta $u.container"; continue; }
  s="${SERVICIO[$u]}"
  for secreto in "tls_${s}_cert" "tls_${s}_key" "fabpilot_ca"; do
    grep -q "^Secret=$secreto," "$f" || mal "$u: no monta $secreto"
  done
  grep -q '^Environment=CA_CERT_FILE=/run/secrets/ca.crt' "$f" || mal "$u: sin CA_CERT_FILE"
done
[ "$fallo" -eq 0 ] && ok "todas las unidades montan su hoja y la CA"

# Server TLS en los dos servidores que no son uvicorn y en los cinco FastAPI.
grep -q '"--certfile", "/run/secrets/tls.crt"' "$raiz/nucleo/Containerfile" || mal "gunicorn sin certfile"
for s in ms-agentes ms-conocimiento ms-ingesta ms-prediccion ms-telemetria; do
  grep -q '"--ssl-certfile", "/run/secrets/tls.crt"' "$raiz/servicios/$s/Containerfile" || mal "$s: uvicorn sin ssl-certfile"
done
[ "$fallo" -eq 0 ] && ok "los siete servidores escuchan TLS"

# Ninguna URL interna en claro.
if grep -R -n -E 'https?://[^" ]*:8000' "$raiz/infra/quadlet" --include='*.container' | grep -v 'https://' | head -3; then
  mal "queda una URL interna http:// en Quadlet"
else
  ok "todas las URLs internas son https://"
fi
nginx_conf="$raiz/infra/proxy/nginx.conf.tpl"
grep -q 'set $django https://django:8000;' "$nginx_conf" || mal "el proxy sigue hablando HTTP con Django"
grep -q 'set $telemetria https://ms-telemetria:8000;' "$nginx_conf" || mal "el proxy sigue hablando HTTP con C-06"
[ "$(grep -c 'proxy_ssl_verify on;' "$nginx_conf")" -ge 3 ] || mal "el proxy no verifica todos los certificados aguas abajo"
grep -q 'proxy_ssl_trusted_certificate /run/secrets/ca.crt;' "$nginx_conf" || mal "el proxy no confía en la CA local"

# La CA y una hoja por servicio se generan desde una sola fuente.
certificados="$raiz/infra/scripts/certificados.sh"
grep -q 'tls_${s}_cert' "$certificados" || mal "certificados.sh no crea los secretos de hoja"
for s in django ms-agentes ms-conocimiento ms-ingesta ms-prediccion ms-telemetria; do
  grep -q "servicios=.*$s" "$certificados" || mal "certificados.sh no incluye a $s"
done

[ "$fallo" -eq 0 ] && echo "OK: TLS interno declarado y verificado en todos los saltos"
exit "$fallo"
