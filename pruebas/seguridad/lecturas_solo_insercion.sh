#!/bin/bash
# DT-68: `svc_telemetria` inserta y lee lecturas, pero no puede modificarlas ni borrarlas, en una base NUEVA creada con el mismo
# script de roles que producción (infra/postgres/init-servicio.sh) y migrada con la imagen de C-06. La base viva puede cumplirlo por
# casualidad de su historia (las tablas antiguas se crearon antes de que el script diera UPDATE por defecto); esta prueba no.
# `rechazo_agregado` sí conserva UPDATE: su contador `ON CONFLICT` lo necesita (DT-58). No toca tu pila. Uso: pruebas/seguridad/lecturas_solo_insercion.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"; red=fabpilot-prueba-lecturas; bd=pg-prueba-lecturas; img=localhost/fabpilot-ms-telemetria:lecturas
source "$raiz/infra/versiones.env"
d=$(mktemp -d); chmod 755 "$d"; trap 'podman rm -f "$bd" >/dev/null 2>&1; podman network rm "$red" >/dev/null 2>&1; rm -rf "$d"' EXIT
podman rm -f "$bd" >/dev/null 2>&1; podman network rm "$red" >/dev/null 2>&1
printf 'solo-pruebas-svc' > "$d/pg_svc"; printf 'solo-pruebas-mig' > "$d/pg_mig"; printf 'solo-pruebas-super' > "$d/pg_super"; chmod 644 "$d"/pg_*
podman build -q -t "$img" "$raiz/servicios/ms-telemetria" >/dev/null || { echo "FALLA  no se pudo construir C-06"; exit 1; }
podman network create "$red" >/dev/null || exit 1
podman run -d --rm --name "$bd" --network "$red" --tmpfs /var/lib/postgresql --security-opt label=disable \
  -v "$d/pg_svc:/run/secrets/pg_svc:ro" -v "$d/pg_mig:/run/secrets/pg_mig:ro" -v "$d/pg_super:/run/secrets/pg_super:ro" \
  -v "$raiz/infra/postgres/init-servicio.sh:/docker-entrypoint-initdb.d/10-init-servicio.sh:ro" \
  -e POSTGRES_PASSWORD_FILE=/run/secrets/pg_super -e DB_NAME=telemetria -e SVC_ROLE=svc_telemetria -e MIG_ROLE=migraciones_telemetria \
  "$POSTGRES_ALPINE" >/dev/null || exit 1
for _ in $(seq 60); do podman exec "$bd" psql -U postgres -h 127.0.0.1 -d telemetria -tAc "select 1 from pg_roles where rolname='migraciones_telemetria'" 2>/dev/null | grep -q 1 && break; sleep 1; done
sleep 2
podman run --rm --network "$red" --security-opt label=disable -e DB_HOST="$bd" -e DB_NAME=telemetria -e DB_USER=migraciones_telemetria \
  -e DB_PASSWORD=solo-pruebas-mig "$img" alembic upgrade head >"$d/mig.err" 2>&1 || { echo "FALLA  migraciones: $(tail -3 "$d/mig.err")"; exit 1; }
p(){ podman exec "$bd" psql -U postgres -d telemetria -tAc "select has_table_privilege('svc_telemetria','telemetria.$1','$2')"; }
fallos=0
comprobar(){ if [ "$(p "$2" "$3")" = "$4" ]; then echo "OK     $1"; else echo "FALLA  $1"; fallos=$((fallos+1)); fi; }
comprobar "svc_telemetria INSERT en lectura"            lectura INSERT t
comprobar "svc_telemetria SELECT en lectura"            lectura SELECT t
comprobar "svc_telemetria NO puede UPDATE en lectura"   lectura UPDATE f
comprobar "svc_telemetria NO puede DELETE en lectura"   lectura DELETE f
comprobar "svc_telemetria UPDATE en rechazo_agregado (contador, DT-58)" rechazo_agregado UPDATE t
[ "$fallos" -eq 0 ] && echo "lecturas de solo inserción: todo en orden" || { echo "lecturas de solo inserción: $fallos fallo(s)"; exit 1; }
