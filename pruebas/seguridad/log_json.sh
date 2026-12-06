#!/bin/bash
# WP-01b / S1: C-02 escribe una línea JSON por petición con el ID que él genera.
# `escape=json` impide falsificar la línea; nunca se registra `$request_uri` (la query puede llevar PII).
# Comprueba la plantilla sin arrancar contenedores. Uso: pruebas/seguridad/log_json.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
fallos=0
ok(){ echo "OK     $1"; }
mal(){ echo "FALLA  $1"; fallos=$((fallos + 1)); }

tpl="$raiz/infra/proxy/nginx.conf.tpl"
grep -q 'log_format json escape=json' "$tpl" \
  && ok 'el formato JSON usa escape=json' \
  || mal 'no hay log_format json escape=json'
grep -q '"request_id":"$request_id"' "$tpl" \
  && ok 'la línea lleva el request_id de nginx' \
  || mal 'la línea no lleva request_id'
grep -q '"ruta":"$uri"' "$tpl" \
  && ok 'se registra la ruta normalizada' \
  || mal 'no se registra $uri'
grep -q '"nivel":"$nivel_log"' "$tpl" \
  && ok 'el nivel sale del estado HTTP' \
  || mal 'sin map $status $nivel_log'
grep -q 'access_log /dev/stdout json;' "$tpl" \
  && ok 'access_log usa el formato json' \
  || mal 'access_log no usa json'
activo=$(grep -vE '^[[:space:]]*#' "$tpl")
if echo "$activo" | grep -q '\$request_uri'; then
  mal 'se registra $request_uri (puede filtrar correos en la query)'
else
  ok 'nunca se registra $request_uri'
fi

if [ "$fallos" -eq 0 ]; then echo 'log JSON: todo en orden'; else echo "log JSON: $fallos fallo(s)"; exit 1; fi
