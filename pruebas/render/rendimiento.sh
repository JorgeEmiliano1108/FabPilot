#!/bin/bash
# Rendimiento de la imagen de Render con los límites del plan gratuito (0,1 CPU, 512 MB): cuánto tarda en despertar, cuánta memoria usa
# cada proceso y cuántas consultas cuesta cada lista. Todo es desechable: no toca tu pila ni el despliegue. Tarda unos 3 minutos.
# Uso: pruebas/render/rendimiento.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"; red=fabpilot-rendimiento; bd=pg-rendimiento; app=app-rendimiento; img=localhost/fabpilot-render:prueba
source "$raiz/infra/versiones.env"  # DT-77: digest único
d=$(mktemp -d); clave=$(openssl rand -hex 16)
limpiar(){ podman rm -f "$app" "$app-consultas" "$bd" >/dev/null 2>&1; podman network rm "$red" >/dev/null 2>&1; }
trap 'limpiar; rm -rf "$d"' EXIT; limpiar
falla(){ echo "FALLA  $*"; exit 1; }

podman build -q -f "$raiz/infra/render/Containerfile" -t "$img" "$raiz" >"$d/build" 2>&1 || { tail -5 "$d/build"; falla "la imagen no construye"; }
podman network create "$red" >/dev/null || falla "no se pudo crear la red"
podman run -d --rm --name "$bd" --network "$red" --tmpfs /var/lib/postgresql -e POSTGRES_PASSWORD="$clave" "$POSTGRES_ALPINE" >/dev/null || falla "PostgreSQL no arrancó"
for _ in $(seq 60); do podman exec "$bd" pg_isready -U postgres -h 127.0.0.1 >/dev/null 2>&1 && break; sleep 1; done; sleep 2
podman exec "$bd" psql -U postgres -v ON_ERROR_STOP=1 -q -c "CREATE ROLE svc_django LOGIN PASSWORD '$clave'" \
  -c "CREATE DATABASE nucleo OWNER svc_django" || falla "no se pudo preparar la base"

entorno=(-e DATABASE_URL="postgresql://svc_django:$clave@$bd:5432/nucleo" -e DJANGO_SECRET_KEY="$(openssl rand -hex 32)"
  -e DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost -e ADMIN_HABILITADO=false -e PORT=10000 -e NIM_API_KEY=sin-clave
  -e DEMO_CLAVE=Clave-desechable-de-pruebas-1)
for n in 01 02 03; do  # claves de un solo uso, nunca las reales
  openssl genpkey -algorithm ed25519 -out "$d/$n" 2>/dev/null || falla "no se pudo generar una clave"
  entorno+=(-e JWT_SA_${n}_PRIVADA="$(cat "$d/$n")" -e JWT_SA_${n}_PUBLICA="$(openssl pkey -in "$d/$n" -pubout)")
done
# Base ya migrada y sembrada: lo que se mide es un despertar, no el primer despliegue.
podman run --rm --network "$red" "${entorno[@]}" -w /app/nucleo "$img" python manage.py preparar_arranque >"$d/previa" 2>&1 || { tail -3 "$d/previa"; falla "no se pudo preparar"; }

podman run --rm --name "$app-consultas" --cpus 0.1 --memory 512m --network "$red" "${entorno[@]}" --security-opt label=disable \
  -v "$raiz/pruebas/render/rendimiento_consultas.py:/tmp/c.py:ro" -w /app/nucleo "$img" sh -c 'python manage.py shell < /tmp/c.py' >"$d/consultas" 2>&1 &
consultas=$!

inicio=$(date +%s)
podman run -d --name "$app" --cpus 0.1 --memory 512m --memory-swap 512m --network "$red" -p 127.0.0.1::10000 "${entorno[@]}" "$img" >/dev/null || falla "la imagen no arrancó"
url="http://$(podman port "$app" 10000)"
until [ "$(curl -s -m 3 -o /dev/null -w '%{http_code}' "$url/api/v1/salud")" = 200 ]; do  # NOSONAR: http local
  [ $(( $(date +%s) - inicio )) -lt 300 ] || { podman logs "$app" 2>&1 | tail -5; falla "no respondió en 300 s"; }
  sleep 1
done
echo "MEDIDA despertar: salud 200 a los $(( $(date +%s) - inicio )) s"
for _ in $(seq 120); do podman logs "$app" 2>&1 | grep -q 'Uvicorn running' && break; sleep 2; done; sleep 20
echo "MEDIDA servicios internos listos a los $(( $(date +%s) - inicio - 20 )) s"
podman exec "$app" sh -c 'for p in /proc/[0-9]*; do m=$(awk "/^Pss:/{print int(\$2/1024)}" $p/smaps_rollup 2>/dev/null); [ "${m:-0}" -gt 5 ] && echo "MEDIDA memoria ${m} MB $(tr "\0" " " <$p/cmdline | cut -c1-70)"; done'
echo "MEDIDA pico de memoria $(( $(podman exec "$app" cat /sys/fs/cgroup/memory.peak) / 1048576 )) MiB de 512"
wait "$consultas" || { tail -5 "$d/consultas"; falla "no se pudieron medir las consultas"; }
grep '^MEDIDA' "$d/consultas"
