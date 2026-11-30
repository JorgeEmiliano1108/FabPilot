#!/bin/bash
# A02:2025 / DT-65: TLS sin tickets, ciphers explícitos y timeouts cortos. No se abre el puerto 80 (D-INF-2 / RNF-01).
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
conf="$raiz/infra/proxy/nginx.conf.tpl"
fallos=0
for directive in \
  'ssl_protocols TLSv1.2 TLSv1.3;' \
  'ssl_ciphers ' \
  'ssl_prefer_server_ciphers on;' \
  'ssl_session_tickets off;' \
  'client_header_timeout ' \
  'client_body_timeout ' \
  'send_timeout ' \
  'keepalive_timeout ' \
  'limit_conn_zone ' \
  'limit_conn conn '; do
  if grep -qF "$directive" "$conf"; then :; else
    echo "FALLA  falta «$directive» en nginx.conf.tpl"; fallos=$((fallos + 1));
  fi
done
if grep -qE '^[[:space:]]*listen[[:space:]]+80([^0-9]|$)' "$conf"; then
  echo "FALLA  se abrió el puerto 80 (RNF-01)"; fallos=$((fallos + 1));
fi
if [ "$fallos" -eq 0 ]; then echo "hardening TLS: todo en orden"; else echo "hardening TLS: $fallos fallo(s)"; exit 1; fi
