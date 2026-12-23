#!/bin/bash
# A1 (auditoría 2026-12, DT-45/DT-07): diagnóstico de solo lectura de la pila viva.
# Comprueba que las unidades instaladas son las de ESTE repositorio, que los contenedores
# clave están sanos y que X-Request-ID viaja por el proxy. No reinicia, no escribe y no
# imprime secretos. Uso: pruebas/smoke_test.sh   (sale 1 si algo falla)
set -uo pipefail
raiz="$(cd "$(dirname "$0")/.." && pwd)"
unidades="${XDG_CONFIG_HOME:-$HOME/.config}/containers/systemd"
fallos=0
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib/comun.sh"
aviso() { echo "AVISO  $1"; }

# 1 · Las unidades instaladas apuntan a este repositorio (si no, la pila no es la del árbol).
if [ -d "$unidades" ]; then
  ajenas=$(find "$unidades" -maxdepth 1 -type l -exec readlink -f {} \; 2>/dev/null | grep -v "^$raiz/" | grep -v '^$' || true)
  if [ -z "$ajenas" ]; then ok "las unidades instaladas apuntan a $raiz"
  else mal "hay unidades de otro árbol instaladas; ejecuta infra/scripts/instalar.sh"; echo "$ajenas" | sed 's/^/         /' | head -5; fi
else
  mal "no existe $unidades: ejecuta infra/scripts/instalar.sh"
fi

# 2 · Contenedores esperados y su salud.
for c in django ms-telemetria ms-prediccion ms-conocimiento postgres-nucleo postgres-telemetria postgres-riesgo postgres-conocimiento; do
  if ! podman container exists "$c" 2>/dev/null; then mal "$c no está corriendo"; continue; fi
  estado=$(podman inspect "$c" --format '{{.State.Status}} {{if .State.Health}}{{.State.Health.Status}}{{else}}sin-healthcheck{{end}}' 2>/dev/null)
  case "$estado" in
    "running healthy"|"running sin-healthcheck") ok "$c: $estado" ;;
    *) mal "$c: $estado (podman logs $c)" ;;
  esac
done
podman container exists proxy 2>/dev/null && ok "proxy está corriendo" || mal "proxy no está corriendo (systemctl --user start proxy)"

# 3 · Montaje mínimo de claves de servicio (no lee secretos).
salida=$(mktemp); trap 'rm -f "$salida"' EXIT
if bash "$raiz/pruebas/seguridad/montajes_de_claves.sh" >"$salida" 2>&1; then
  ok "montajes_de_claves.sh en verde"
else
  mal "montajes_de_claves.sh falló"; tail -5 "$salida"
fi

# 4 · Salud directa de Django (TLS interno con la CA montada en el contenedor).
# DT-113: el esquema real de la base del núcleo coincide con los modelos (solo lectura, con el rol de la aplicación).
if podman exec django python manage.py verificar_esquema >"$salida" 2>&1; then ok "esquema del núcleo: coincide con los modelos"
else mal "esquema del núcleo diverge de los modelos (DT-113)"; tail -6 "$salida"; fi
if podman exec django python -c "import ssl,urllib.request,sys; ctx=ssl.create_default_context(cafile='/run/secrets/ca.crt'); sys.exit(0 if urllib.request.urlopen('https://127.0.0.1:8000/api/v1/salud',context=ctx,timeout=3).status==200 else 1)" 2>/dev/null; then
  ok "django responde /api/v1/salud por HTTPS"
elif podman exec django python -c "import urllib.request,sys; r=urllib.request.Request('http://127.0.0.1:8000/api/v1/salud',headers={'X-Forwarded-Proto':'https'}); sys.exit(0 if urllib.request.urlopen(r,timeout=3).status==200 else 1)" 2>/dev/null; then
  mal "django responde por HTTP pero no por HTTPS: la imagen fijada es anterior al TLS interno (DT-09/DT-45)"
else
  mal "django no responde /api/v1/salud (podman logs django)"
fi

# 5 · X-Request-ID por el proxy (cabecera de correlación de DT-07/DT-82).
if podman container exists proxy 2>/dev/null; then
  cabeceras=$(curl -sk -D - -o /dev/null --max-time 5 https://127.0.0.1:8443/api/v1/salud 2>/dev/null || true)
  if echo "$cabeceras" | grep -qi '^x-request-id:'; then
    ok "el proxy devuelve X-Request-ID"
  else
    mal "el proxy no devuelve X-Request-ID (¿imagen o unidad vieja?)"
  fi
  # La misma cabecera debe ir al núcleo: si el proxy la genera y el núcleo no la recibe, no correlaciona.
  if echo "$cabeceras" | grep -q '^HTTP/'; then ok "el proxy responde en 8443"; else mal "el proxy no responde en 8443"; fi
else
  aviso "sin proxy no se puede comprobar X-Request-ID"
fi

# 6 · Correlación de extremo a extremo (DT-82): el ID que entra por el proxy sale en la línea de seguridad con `ts` y `nivel`, en el núcleo
# y en un servicio. Usa un 401 (GET sin token): no escribe nada.
linea_con_id() { # contenedor id [evento] → la línea JSON del registro que lleva ese ID (y ese evento, si se pide)
  podman logs --since 2m "$1" 2>&1 | grep -F "\"solicitud\": \"$2\"" | grep -F "${3:-}" | head -1
}
formato_unico() { grep -q '"ts":' <<<"$1" && grep -q '"nivel":' <<<"$1" && grep -q '"logger":' <<<"$1"; }
if podman container exists proxy 2>/dev/null && podman container exists django 2>/dev/null; then
  id=$(head -c16 /dev/urandom | xxd -p)
  curl -sk -o /dev/null --max-time 5 -H "X-Request-ID: $id" https://127.0.0.1:8443/api/v1/maquinas/ 2>/dev/null || true
  sleep 1
  for evento in solicitud_denegada '"evento": "acceso"'; do
    linea=$(linea_con_id django "$id" "$evento")
    if [ -n "$linea" ] && formato_unico "$linea"; then ok "el núcleo registra el ID del proxy con ts, nivel y logger ($evento)"
    else mal "el núcleo no registra el ID del proxy con el formato único ($evento; podman logs django)"; fi
  done
fi
if podman container exists ms-agentes 2>/dev/null && podman container exists ms-telemetria 2>/dev/null; then
  id=$(head -c16 /dev/urandom | xxd -p)
  podman exec -i ms-agentes python - "$id" >/dev/null 2>&1 <<'PY' || true
import ssl, sys, urllib.request
c = ssl.create_default_context(); c.check_hostname = False; c.verify_mode = ssl.CERT_NONE
try: urllib.request.urlopen(urllib.request.Request("https://ms-telemetria:8000/v1/lecturas", headers={"X-Request-ID": sys.argv[1]}), context=c)
except Exception: pass
PY
  sleep 1
  for evento in solicitud_denegada '"evento": "acceso"'; do
    linea=$(linea_con_id ms-telemetria "$id" "$evento")
    if [ -n "$linea" ] && formato_unico "$linea"; then ok "ms-telemetria registra el ID recibido con el mismo formato ($evento)"
    else mal "ms-telemetria no registra el ID recibido con el formato único ($evento; podman logs ms-telemetria)"; fi
  done
fi

# 7 · DT-126: los temporizadores (respaldo, lote de riesgo, avisos, retención, frescura) están habilitados, activos y sin fallo.
for t in "$raiz"/infra/quadlet/*.timer; do
  n=$(basename "$t"); s=$(sed -n 's/^Unit=//p' "$t")
  if [ "$(systemctl --user is-enabled "$n" 2>/dev/null)" != enabled ] || ! systemctl --user is-active --quiet "$n"; then
    mal "$n no está habilitado y activo (ejecuta infra/scripts/instalar.sh)"
  elif systemctl --user is-failed --quiet "$s"; then mal "$s falló en su última ejecución (journalctl --user -u $s)"
  else ok "$n activo"; fi
done

echo
[ "$fallos" -eq 0 ] && { echo "pila viva: todo en orden"; exit 0; }
echo "pila viva: $fallos fallo(s)"; exit 1
