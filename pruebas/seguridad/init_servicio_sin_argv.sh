#!/bin/bash
# Las contraseñas de los roles de PostgreSQL no pasan por los argumentos de ningún proceso (DT-69, S-33; A02:2025).
# 1) Estática: `init-servicio.sh` no pasa `svc_pw` ni `mig_pw` con `-v`. 2) Dinámica: en un PostgreSQL desechable el script crea los dos
# roles y cada uno inicia sesión con la contraseña de su secreto. Uso: pruebas/seguridad/init_servicio_sin_argv.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
fallos=0; ok(){ echo "OK     $1"; }; mal(){ echo "FALLA  $1"; fallos=$((fallos + 1)); }
if grep -qE -- '-v +(svc_pw|mig_pw)' "$raiz/infra/postgres/init-servicio.sh"; then mal "init-servicio.sh pasa una contraseña con -v (visible en /proc)"
else ok "init-servicio.sh no pasa contraseñas con -v"; fi
n=pg-prueba-init-servicio; d=$(mktemp -d)
trap 'podman rm -f "$n" >/dev/null 2>&1; rm -rf "$d"' EXIT
mkdir "$d/s"; printf 'clave-svc-de-prueba' > "$d/s/pg_svc"; printf 'clave-mig-de-prueba' > "$d/s/pg_mig"; chmod -R a+rX "$d"
podman run -d --rm --name "$n" --tmpfs /var/lib/postgresql -e POSTGRES_PASSWORD=solo-pruebas -v "$d/s:/run/secrets:ro,z" \
  -v "$raiz/infra/postgres:/ini:ro,z" docker.io/library/postgres:18-alpine@sha256:10a5c69a83035ab5239f5620d708520e8b28f5aa1f2b20143e6024532edadfb5 >/dev/null
# 127.0.0.1 es `trust` en la imagen oficial: las sesiones se abren por la IP del contenedor, donde sí se exige la contraseña.
for _ in $(seq 40); do podman exec "$n" pg_isready -U postgres -h 127.0.0.1 >/dev/null 2>&1 && break; sleep 1; done; sleep 2
ip=$(podman exec "$n" hostname -i | awk '{print $1}')
if podman exec -e DB_NAME=t -e SVC_ROLE=svc_t -e MIG_ROLE=mig_t "$n" bash /ini/init-servicio.sh >/dev/null 2>&1; then ok "init-servicio.sh crea la base y los roles"
else mal "init-servicio.sh falló"; fi
podman exec -e PGPASSWORD=clave-svc-de-prueba "$n" psql -h "$ip" -U svc_t -d t -Atc "select 1" >/dev/null 2>&1 && ok "svc_t inicia sesión con su secreto" || mal "svc_t no inicia sesión"
podman exec -e PGPASSWORD=clave-mig-de-prueba "$n" psql -h "$ip" -U mig_t -d t -Atc "select 1" >/dev/null 2>&1 && ok "mig_t inicia sesión con su secreto" || mal "mig_t no inicia sesión"
podman exec -e PGPASSWORD=otra "$n" psql -h "$ip" -U svc_t -d t -Atc "select 1" >/dev/null 2>&1 && mal "svc_t acepta una contraseña ajena" || ok "svc_t rechaza una contraseña ajena"
[ "$fallos" -eq 0 ] && echo "init-servicio: todo en orden" || { echo "init-servicio: $fallos fallo(s)"; exit 1; }
