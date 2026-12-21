#!/bin/bash
# Fase 0 (WP-05): C-02 es la fuente autoritativa de X-Request-ID. El núcleo y los
# servicios lo aceptan, pero sin la directiva en nginx la traza se corta en el borde.
# Comprueba plantilla y middleware; no arranca contenedores. Uso: pruebas/seguridad/correlacion.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
fallos=0
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../lib/comun.sh"

tpl="$raiz/infra/proxy/nginx.conf.tpl"
grep -q 'add_header X-Request-ID $id_de_peticion always;' "$tpl" \
  && ok "nginx emite X-Request-ID también en 404/413/429/502" \
  || mal "nginx no emite X-Request-ID"
grep -q 'proxy_hide_header X-Request-ID;' "$tpl" \
  && ok "nginx descarta la cabecera del destino" \
  || mal "nginx no descarta la cabecera del destino"
grep -q 'map $http_x_request_id $id_de_peticion' "$tpl" \
  && grep -q '"~^\[0-9A-Fa-f\]{32}\$" \$http_x_request_id;' "$tpl" \
  && grep -q 'default $request_id;' "$tpl" \
  && ok "el ID del cliente se acepta solo con 32 hex; si no, lo genera nginx" \
  || mal "el ID del cliente no se valida o no hay respaldo de nginx"
n=$(grep -c 'proxy_set_header X-Request-ID $id_de_peticion;' "$tpl")
[ "$n" -ge 3 ] \
  && ok "nginx propaga el ID en $n ubicaciones (2 API + ingesta)" \
  || mal "nginx propaga el ID en $n ubicaciones (se esperaban al menos 3)"

for f in "$raiz/nucleo/nucleo_comun/correlacion.py" $(find "$raiz/servicios" -name 'correlacion.py' -not -path '*/.venv/*'); do
  if grep -q 'X-Request-ID' "$f"; then ok "$(basename "$(dirname "$f")") acepta o genera X-Request-ID"; else mal "$(basename "$(dirname "$f")") no conoce X-Request-ID"; fi
done

# DT-82: la línea de acceso de uvicorn no es JSON ni lleva el ID; la sustituye la del middleware (`acceso`).
for f in "$raiz"/servicios/*/Containerfile; do
  s=$(basename "$(dirname "$f")")
  if grep -q '^CMD \["uvicorn".*"--no-access-log"' "$f"; then ok "$s apaga el access log de uvicorn (lo escribe el middleware con el ID)"
  else mal "$s deja el access log de uvicorn, que no lleva el ID de la solicitud"; fi
done

if [ "$fallos" -eq 0 ]; then echo "correlación: todo en orden"; else echo "correlación: $fallos fallo(s)"; exit 1; fi
