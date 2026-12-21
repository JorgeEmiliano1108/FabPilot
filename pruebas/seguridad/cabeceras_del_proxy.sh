#!/bin/bash
# El proxy C-02 publica las cabeceras de seguridad, no expone la API interna y limita el ritmo (AU-4; DT-06, DT-14; A02:2025, API4:2023, P-S09).
# Construye la imagen del proxy con etiqueta propia (:cabeceras), la levanta en una red desechable con un certificado temporal y comprueba,
# con `curl` desde dentro del contenedor (el proxy resuelve sus destinos de forma perezosa, así que arranca sin los servicios detrás):
#  1. Cabeceras de seguridad en respuestas 200 y 404 (están con `always`), y que `Server` no revela la versión.
#  2. `/api/interno/` da 404 también con rutas disfrazadas (barras dobles, `.` y `..`, `%69` en lugar de `i`): un 502 o 504 significaría
#     que la petición llegó a reenviarse. Esto cubre el hueco de P-S09, que solo escanea puertos.
#  3. Un destino que ya pone sus propias cabeceras (Django las pone) no produce valores duplicados ni contradictorios: nginx es la única fuente.
#  4. Tamaño del cuerpo: 1 MB en toda la API y en /ingesta/, salvo la ruta exacta de importación de paros (2 MB, RF-18); cualquier otra ruta conserva el 1 MB.
#  5. Pasado el límite de ritmo (20 r/s con ráfaga de 40 en /api/), la API responde 429.
# No toca tu pila. Uso: pruebas/seguridad/cabeceras_del_proxy.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"; img=localhost/fabpilot-proxy:cabeceras; red=fabpilot-prueba-proxy; c=proxy-cabeceras
d=$(mktemp -d); chmod 755 "$d"
limpiar(){ podman rm -f "$c" fake-upstream >/dev/null 2>&1; podman network rm "$red" >/dev/null 2>&1; rm -rf "$d"; }; trap limpiar EXIT; limpiar >/dev/null 2>&1; d=$(mktemp -d); chmod 755 "$d"
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../lib/comun.sh"
podman build -q -t "$img" "$raiz/infra/proxy" >/dev/null 2>&1 || { echo "FALLA  no se pudo construir el proxy"; exit 1; }
openssl req -x509 -newkey rsa:2048 -nodes -subj "/CN=localhost" -days 1 -keyout "$d/tls.key" -out "$d/tls.crt" >/dev/null 2>&1 && chmod 644 "$d"/tls.*
# DT-08: el proxy verifica el certificado del destino. Esta prueba crea una CA y una hoja para `django`.
openssl req -x509 -newkey rsa:2048 -nodes -subj "/CN=Prueba CA" -days 1 -keyout "$d/ca.key" -out "$d/ca.crt" >/dev/null 2>&1
openssl req -newkey rsa:2048 -nodes -subj "/CN=django" -keyout "$d/django.key" -out "$d/django.csr" >/dev/null 2>&1
printf 'subjectAltName=DNS:django\n' > "$d/django.ext"
openssl x509 -req -in "$d/django.csr" -CA "$d/ca.crt" -CAkey "$d/ca.key" -CAcreateserial -days 1 \
  -extfile "$d/django.ext" -out "$d/django.crt" >/dev/null 2>&1
chmod 644 "$d"/*.crt "$d"/*.key
podman network create "$red" >/dev/null || exit 1
podman run -d --rm --name "$c" --network "$red" --user 101 --read-only --cap-drop all --security-opt no-new-privileges --security-opt label=disable --tmpfs /tmp \
  --tmpfs /run/secrets \
  -v "$d/tls.crt:/run/secrets/tls.crt:ro" -v "$d/tls.key:/run/secrets/tls.key:ro" \
  -v "$d/ca.crt:/run/secrets/ca.crt:ro" "$img" >/dev/null || { echo "FALLA  no arrancó el proxy"; exit 1; }
curl_(){ podman exec "$c" curl -sk "$@"; }
for _ in $(seq 30); do [ "$(curl_ -o /dev/null -w '%{http_code}' https://127.0.0.1:8443/salud 2>/dev/null)" = 200 ] && break; sleep 1; done

# 1. Cabeceras
declare -A ESPERADAS=( [strict-transport-security]="max-age=31536000; includeSubDomains" [content-security-policy]="default-src 'none'; frame-ancestors 'none'"
  [x-frame-options]="DENY" [referrer-policy]="no-referrer" [permissions-policy]="geolocation=(), microphone=(), camera=()"
  [x-content-type-options]="nosniff" [cache-control]="no-store" )
for ruta in /salud /no-existe /api/interno/v1/alertas/; do
  cab=$(curl_ -D - -o /dev/null "https://127.0.0.1:8443$ruta" | tr -d '\r' | tr 'A-Z' 'a-z')
  codigo=$(echo "$cab" | awk 'NR==1{print $2}'); faltan=""
  for h in "${!ESPERADAS[@]}"; do
    valor=$(echo "$cab" | sed -n "s/^$h: //p" | head -1); esperado=$(echo "${ESPERADAS[$h]}" | tr 'A-Z' 'a-z')
    [ "$valor" = "$esperado" ] || faltan="$faltan $h"
  done
  if [ -z "$faltan" ]; then ok "$ruta ($codigo): las 7 cabeceras de seguridad con su valor"; else mal "$ruta ($codigo): cabecera ausente o con otro valor:$faltan"; fi
  if echo "$cab" | grep -E '^server:' | grep -q '[0-9]'; then mal "$ruta: la cabecera Server revela una versión"; fi
done

# 2. API interna: 404 aunque se disfrace la ruta
for p in "/api/interno/v1/alertas/" "/api//interno/v1/alertas/" "/api/./interno/v1/alertas/" "/api/x/../interno/v1/alertas/" "/api/%69nterno/v1/alertas/" "/API/interno/v1/alertas/"; do
  codigo=$(curl_ --path-as-is -o /dev/null -w '%{http_code}' "https://127.0.0.1:8443$p")
  if [ "$codigo" = 404 ]; then ok "$p -> 404"; else mal "$p -> $codigo (se esperaba 404; 502 o 504 indicarían que se reenvió)"; fi
done

# 3. Destino con cabeceras propias: se levanta un servidor falso con el alias `django` (no el nombre, que usa tu pila) que dice lo contrario.
podman run -d --rm --name fake-upstream --network "$red" --network-alias django --read-only --cap-drop all --security-opt no-new-privileges --security-opt label=disable --user 10001 \
  --tmpfs /run/secrets \
  -v "$d/django.crt:/run/secrets/tls.crt:ro" -v "$d/django.key:/run/secrets/tls.key:ro" \
  docker.io/library/python:3.14-slim@sha256:f184ac0582d6fbb935f7398493e0e2dc0a378afb0ee0ce9fe9cf42529e419f76 python -c "
import ssl
from http.server import BaseHTTPRequestHandler, HTTPServer
class H(BaseHTTPRequestHandler):
    def do_GET(s):
        s.send_response(200)
        for k, v in (('X-Frame-Options', 'SAMEORIGIN'), ('Referrer-Policy', 'same-origin'), ('X-Content-Type-Options', 'nosniff')): s.send_header(k, v)
        s.end_headers(); s.wfile.write(b'ok')
    def log_message(*a): pass
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain('/run/secrets/tls.crt', '/run/secrets/tls.key')
srv = HTTPServer(('0.0.0.0', 8000), H)
srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
srv.serve_forever()" >/dev/null
for _ in $(seq 20); do [ "$(curl_ -o /dev/null -w '%{http_code}' https://127.0.0.1:8443/api/v1/prueba 2>/dev/null)" = 200 ] && break; sleep 1; done
cab=$(curl_ -D - -o /dev/null https://127.0.0.1:8443/api/v1/prueba | tr -d '\r' | tr 'A-Z' 'a-z')
for par in "x-frame-options:deny" "referrer-policy:no-referrer" "x-content-type-options:nosniff"; do
  h=${par%%:*}; v=${par#*:}; n=$(echo "$cab" | grep -c "^$h:"); val=$(echo "$cab" | sed -n "s/^$h: //p" | head -1)
  if [ "$n" = 1 ] && [ "$val" = "$v" ]; then ok "con un destino que dice otra cosa, $h aparece una vez y vale $v"; else mal "$h aparece $n vez/veces con valor '$val' (se esperaba una vez con $v)"; fi
done

# 3b. DT-57: /api/admin/ solo desde loopback (cerrado por defecto). Otro contenedor de la red da 403; el propio proxy sí llega a Django.
desde_otro=$(podman run --rm --network "$red" --security-opt label=disable --entrypoint curl "$img" -sk -o /dev/null -w '%{http_code}' "https://$c:8443/api/admin/login/")
if [ "$desde_otro" = 403 ]; then ok "/api/admin/ desde otra IP de la red -> 403"; else mal "/api/admin/ desde otra IP -> $desde_otro (se esperaba 403)"; fi
desde_loopback=$(curl_ -o /dev/null -w '%{http_code}' https://127.0.0.1:8443/api/admin/login/)
if [ "$desde_loopback" = 200 ]; then ok "/api/admin/ desde loopback llega a Django (200)"; else mal "/api/admin/ desde loopback -> $desde_loopback (se esperaba 200)"; fi
otra_api=$(podman run --rm --network "$red" --security-opt label=disable --entrypoint curl "$img" -sk -o /dev/null -w '%{http_code}' "https://$c:8443/api/v1/prueba")
if [ "$otra_api" = 200 ]; then ok "el resto de /api/ sigue abierto desde la red (200)"; else mal "/api/v1/prueba desde la red -> $otra_api (se esperaba 200)"; fi

# 4. Tamaño del cuerpo. El destino falso solo contesta GET: una petición que LLEGA a él recibe 501; una que nginx corta por tamaño recibe 413.
podman exec "$c" sh -c 'head -c 1500000 /dev/zero > /tmp/b15; head -c 3000000 /dev/zero > /tmp/b30'
codigo_post(){ podman exec "$c" curl -sk -X POST --data-binary "@$2" -o /dev/null -w '%{http_code}' "https://127.0.0.1:8443$1"; }
for caso in "/api/v1/paros/importar/ b15 llega" "/api/v1/paros/importar/ b30 413" "/api/v1/maquinas/ b15 413" "/ingesta/lecturas b15 413"; do
  set -- $caso; r=$(codigo_post "$1" "/tmp/$2")
  if [ "$3" = llega ]; then
    if [ "$r" != 413 ] && [ "$r" != 000 ]; then ok "POST de ${2#b} (1,5 MB o 3 MB) a $1 llega al destino ($r)"; else mal "POST ($2) a $1 dio $r y debía llegar al destino"; fi
  else
    if [ "$r" = 413 ]; then ok "POST ($2) a $1 -> 413"; else mal "POST ($2) a $1 -> $r (se esperaba 413)"; fi
  fi
done

# 5. Límite de ritmo
# Un solo curl con 300 peticiones en paralelo: procesos curl sueltos irían más despacio que el límite (20 r/s y ráfaga de 40) y no lo superarían.
cuenta=$(podman exec "$c" curl -sk -Z --parallel-max 100 -o /dev/null -w '%{http_code}\n' "https://127.0.0.1:8443/api/v1/salud?n=[1-300]" | sort | uniq -c | tr -s ' ' | tr '\n' ';')
if echo "$cuenta" | grep -q ' 429;'; then ok "300 peticiones en paralelo a /api/: ${cuenta}hay 429"; else mal "300 peticiones en paralelo a /api/ no dieron ningún 429: $cuenta"; fi

if [ "$fallos" -eq 0 ]; then echo "proxy: todo en orden"; else echo "proxy: $fallos fallo(s)"; exit 1; fi
