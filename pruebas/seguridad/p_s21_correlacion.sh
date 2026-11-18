#!/bin/bash
# S3 / DT-07 / DT-82 (A09:2025): cada petición que entra por el proxy lleva un `X-Request-ID` autoritativo, la línea de acceso
# del proxy es JSON con ese ID y sin query, y un destino que devuelve su propio ID no lo duplica ni lo impone.
# Autónomo: construye el proxy (:correlacion) y lo levanta en una red desechable con un destino falso que responde con su propia
# cabecera. No toca tu pila. Con --pila-viva solo comprueba la cabecera en la salud de https://localhost:8443 (no martilla 429).
# Uso: pruebas/seguridad/p_s21_correlacion.sh [--pila-viva]
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
fallos=0; ok(){ echo "OK     $1"; }; mal(){ echo "FALLA  $1"; fallos=$((fallos + 1)); }
valido(){ [[ "$1" =~ ^[A-Za-z0-9-]{8,64}$ ]]; }
json_campo(){ python3 -c 'import json,sys; print(json.load(sys.stdin).get(sys.argv[1], ""))' "$1"; }

if [ "${1:-}" = "--pila-viva" ]; then
  cab=$(curl -sk -D - -o /dev/null https://localhost:8443/api/v1/salud | tr -d '\r' | tr 'A-Z' 'a-z')
  id=$(echo "$cab" | sed -n 's/^x-request-id: //p' | head -1)
  if valido "$id"; then ok "pila viva: la salud trae X-Request-ID ($id)"; else mal "pila viva: la salud no trae un X-Request-ID válido ('$id')"; fi
  cab=$(curl -sk -D - -o /dev/null -H 'X-Request-ID: cliente-123' https://localhost:8443/api/v1/salud | tr -d '\r' | tr 'A-Z' 'a-z')
  id=$(echo "$cab" | sed -n 's/^x-request-id: //p' | head -1)
  if valido "$id" && [ "$id" != cliente-123 ]; then ok "pila viva: el proxy pisa el ID del cliente ($id)"; else mal "pila viva: el proxy conservó el ID del cliente ('$id')"; fi
  if [ "$fallos" -eq 0 ]; then echo "correlación (pila viva): todo en orden"; else echo "correlación (pila viva): $fallos fallo(s)"; fi
  exit "$fallos"
fi

img=localhost/fabpilot-proxy:correlacion; red=fabpilot-prueba-s21; c=proxy-correlacion
d=$(mktemp -d); chmod 755 "$d"
limpiar(){ podman rm -f "$c" fake-s21 >/dev/null 2>&1; podman network rm "$red" >/dev/null 2>&1; rm -rf "$d"; }; trap limpiar EXIT; limpiar >/dev/null 2>&1
d=$(mktemp -d); chmod 755 "$d"
podman build -q -t "$img" "$raiz/infra/proxy" >/dev/null 2>&1 || { echo "FALLA  no se pudo construir el proxy"; exit 1; }
mkdir -p "$d/secrets"
openssl req -x509 -newkey rsa:2048 -nodes -subj "/CN=localhost" -days 1 -keyout "$d/secrets/tls.key" -out "$d/secrets/tls.crt" >/dev/null 2>&1 && chmod 644 "$d"/secrets/tls.*
podman network create "$red" >/dev/null || exit 1
# Destino falso: contesta 200 con su propio X-Request-ID y con el mismo ID que le llegó, para ver cuál sobrevive.
podman run -d --rm --name fake-s21 --network "$red" --network-alias django --read-only --cap-drop all --security-opt no-new-privileges --user 10001 \
  docker.io/library/python:3.14-slim@sha256:af8a5aa14780025dbfbcfbc81bd8a91ebd87711dd5b0f48ed71090949dd7cb1d python -c "
from http.server import BaseHTTPRequestHandler, HTTPServer
class H(BaseHTTPRequestHandler):
    def do_GET(s):
        s.send_response(200)
        s.send_header('X-Request-ID', 'upstream-999')
        s.send_header('Content-Type', 'application/json')
        s.end_headers(); s.wfile.write(b'{\"visto\":\"' + s.headers.get('X-Request-ID', '').encode() + b'\"}')
    def log_message(*a): pass
HTTPServer(('0.0.0.0', 8000), H).serve_forever()" >/dev/null
podman run -d --rm --name "$c" --network "$red" --user 101 --read-only --cap-drop all --security-opt no-new-privileges --security-opt label=disable --tmpfs /tmp \
  -v "$d/secrets:/run/secrets:ro" "$img" >/dev/null || { echo "FALLA  no arrancó el proxy"; exit 1; }
curl_(){ podman exec "$c" curl -sk "$@"; }
for _ in $(seq 30); do [ "$(curl_ -o /dev/null -w '%{http_code}' https://127.0.0.1:8443/salud 2>/dev/null)" = 200 ] && break; sleep 1; done
for _ in $(seq 20); do [ "$(curl_ -o /dev/null -w '%{http_code}' https://127.0.0.1:8443/api/v1/prueba 2>/dev/null)" = 200 ] && break; sleep 1; done

log_json(){ podman logs "$c" 2>&1 | grep '"logger":"proxy"' | tail -1; }

# 1. Sin cabecera: nginx genera un ID, lo devuelve y lo escribe en su línea de acceso.
cab=$(curl_ -D - -o /dev/null "https://127.0.0.1:8443/api/v1/prueba" | tr -d '\r' | tr 'A-Z' 'a-z')
id=$(echo "$cab" | sed -n 's/^x-request-id: //p' | head -1)
linea=$(log_json)
if valido "$id"; then ok "sin cabecera: el proxy genera X-Request-ID ($id)"; else mal "sin cabecera: X-Request-ID ausente o inválido ('$id')"; fi
if [ "$(echo "$linea" | json_campo request_id)" = "$id" ]; then ok "la línea de acceso lleva el mismo request_id"; else mal "la línea de acceso no lleva el ID de la respuesta: $linea"; fi
if [ "$(echo "$linea" | json_campo evento)" = acceso ] && [ "$(echo "$linea" | json_campo estado)" = 200 ]; then ok "la línea es un acceso 200"; else mal "línea de acceso inesperada: $linea"; fi

# 2. El proxy es autoritativo: pisa la cabecera del cliente.
cab=$(curl_ -D - -o /dev/null -H 'X-Request-ID: cliente-123' "https://127.0.0.1:8443/api/v1/prueba" | tr -d '\r' | tr 'A-Z' 'a-z')
id=$(echo "$cab" | sed -n 's/^x-request-id: //p' | head -1)
if valido "$id" && [ "$id" != cliente-123 ]; then ok "el ID del cliente se sustituye por uno del proxy ($id)"; else mal "el proxy aceptó el ID del cliente ('$id')"; fi

# 3. La cabecera del destino no se cuela ni duplica. Cabecera y cuerpo se leen de la misma petición.
podman exec "$c" curl -sk -D /tmp/h3 -o /tmp/b3 "https://127.0.0.1:8443/api/v1/prueba"
cab=$(podman exec "$c" cat /tmp/h3 | tr -d '\r' | tr 'A-Z' 'a-z')
id=$(echo "$cab" | sed -n 's/^x-request-id: //p' | head -1)
n=$(echo "$cab" | grep -c '^x-request-id:')
if [ "$n" = 1 ] && [ "$id" != upstream-999 ]; then ok "el X-Request-ID del destino (upstream-999) se descarta y queda uno solo"; else mal "cabeceras X-Request-ID: $n con valor '$id' (se esperaba una, distinta de upstream-999)"; fi
llego=$(podman exec "$c" cat /tmp/b3 | python3 -c 'import json,sys; print(json.load(sys.stdin).get("visto", ""))')
if [ -n "$id" ] && [ "$llego" = "$id" ]; then ok "el destino recibió el ID del proxy ($llego)"; else mal "el destino recibió '$llego' y el proxy devolvió '$id'"; fi

# 4. La query no llega al log (puede llevar un correo), y un 404 también lleva ID y nivel WARNING.
curl_ -o /dev/null "https://127.0.0.1:8443/api/v1/prueba?email=persona@ejemplo.com"
if ! podman logs "$c" 2>&1 | grep -q 'persona@ejemplo.com'; then ok "la query con un correo no aparece en el log"; else mal "la query del cliente llegó al log"; fi
cab=$(curl_ -D - -o /dev/null "https://127.0.0.1:8443/no-existe" | tr -d '\r' | tr 'A-Z' 'a-z')
id=$(echo "$cab" | sed -n 's/^x-request-id: //p' | head -1); linea=$(log_json)
if valido "$id" && [ "$(echo "$linea" | json_campo estado)" = 404 ] && [ "$(echo "$linea" | json_campo nivel)" = WARNING ]; then ok "un 404 lleva ID y se registra como WARNING"; else mal "404 sin ID o con línea inesperada: '$id' / $linea"; fi

# 5. La cabecera del cliente no puede falsificar la línea: un intento de inyección queda escapado.
curl_ -o /dev/null -H 'X-Request-ID: a\",\"nivel\":\"FALSO' "https://127.0.0.1:8443/api/v1/prueba"
linea=$(log_json)
if echo "$linea" | python3 -c 'import json,sys; json.load(sys.stdin)' >/dev/null 2>&1 && [ "$(echo "$linea" | json_campo nivel)" != FALSO ]; then ok "un intento de inyección deja la línea JSON bien formada"; else mal "la línea JSON se pudo falsificar: $linea"; fi

if [ "$fallos" -eq 0 ]; then echo "correlación: todo en orden"; else echo "correlación: $fallos fallo(s)"; exit 1; fi
