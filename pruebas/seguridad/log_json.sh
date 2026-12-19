#!/bin/bash
# WP-01b / S1: C-02 escribe una línea JSON por petición con el ID que él genera.
# `escape=json` impide falsificar la línea; nunca se registra `$request_uri` (la query puede llevar PII).
# Comprueba la plantilla sin arrancar contenedores. Uso: pruebas/seguridad/log_json.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
fallos=0
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../lib/comun.sh"

tpl="$raiz/infra/proxy/nginx.conf.tpl"
grep -q 'log_format json escape=json' "$tpl" \
  && ok 'el formato JSON usa escape=json' \
  || mal 'no hay log_format json escape=json'
# El ID de la línea sale de `$id_de_peticion`: el de la app si trae exactamente 32 hex, y si no el que genera nginx (`$request_id`).
grep -q '"request_id":"$id_de_peticion"' "$tpl" \
  && ok 'la línea lleva el request_id (el de la app si es válido, si no el de nginx)' \
  || mal 'la línea no lleva request_id'
grep -Pzoq 'map \$http_x_request_id \$id_de_peticion \{\s*default \$request_id;\s*"~\^\[0-9A-Fa-f\]\{32\}\$" \$http_x_request_id;' "$tpl" \
  && ok 'solo se acepta un ID de la app de exactamente 32 hex; lo demás cae al de nginx' \
  || mal 'el mapa del ID no acota la forma del ID de la app'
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
