#!/bin/bash
# Simulacro de restauración (DT-39; ISO/IEC 25012 recuperabilidad): descifra un respaldo de `respaldar.sh`, lo restaura en un PostgreSQL
# DESECHABLE (sin red, en memoria, creado con el mismo `init-servicio.sh` y los mismos secretos que el de producción) y compara las filas por
# tabla con las que registró el respaldo. NO toca la base viva: reemplazarla es un procedimiento manual del runbook (PL-77), no un script.
# Uso: infra/scripts/restaurar.sh <respaldo.dump.gpg> [--conservar]     (--conservar deja el contenedor para inspeccionarlo)
#   RESPALDO_CLAVE  archivo con la frase de cifrado (por defecto ~/.config/fabpilot/respaldo.clave)
set -euo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
archivo="${1:?uso: restaurar.sh <respaldo.dump.gpg> [--conservar]}"; conservar="${2:-}"
clave="${RESPALDO_CLAVE:-${XDG_CONFIG_HOME:-$HOME/.config}/fabpilot/respaldo.clave}"
[ -f "$archivo" ] && [ -f "$archivo.conteos" ] && [ -f "$archivo.sha256" ] || { echo "FALLA  faltan $archivo, .conteos o .sha256"; exit 1; }
[ -f "$clave" ] || { echo "FALLA  no existe la clave $clave"; exit 1; }
base="$(basename "$archivo")"; base="${base%%-*}"
# Cada base se recrea con el MISMO script de inicialización que producción: riesgo da
# CREATE en su esquema y conocimiento necesita la extensión vectorial (ADR 0044/0055).
case "$base" in
  nucleo)       svc=svc_django;        mig=migraciones_nucleo;     init=init-servicio.sh;  extras=() ;;
  telemetria)   svc=svc_telemetria;    mig=migraciones_telemetria; init=init-servicio.sh;  extras=() ;;
  riesgo)       svc=svc_riesgo;        mig=migraciones_riesgo;     init=init-riesgo.sh;    extras=() ;;
  conocimiento) svc=svc_conocimiento;  mig=mig_conocimiento;       init=init-servicio.sh;  extras=(20-conocimiento.sh) ;;
  *) echo "FALLA  base desconocida: $base"; exit 1 ;;
esac

# 1. Integridad antes de descifrar: el hash registrado al respaldar.
( cd "$(dirname "$archivo")" && sha256sum --check --quiet "$(basename "$archivo").sha256" ) \
  || { echo "FALLA  el respaldo no coincide con su .sha256 (alterado o corrupto)"; exit 1; }

# 2. PostgreSQL desechable con la misma imagen que producción.
imagen="$(sed -n 's/^Image=//p' "$raiz/infra/quadlet/postgres-$base.container")"
ct="pg-restaurado-$base-$$"
limpiar(){ [ "$conservar" = --conservar ] || podman rm -f "$ct" >/dev/null 2>&1 || true; }
trap limpiar EXIT
podman run -d --rm --name "$ct" --network none --tmpfs /var/lib/postgresql \
  --secret "pg_${base}_super,target=/run/secrets/pg_super" --secret "pg_${base}_svc,target=/run/secrets/pg_svc" --secret "pg_${base}_mig,target=/run/secrets/pg_mig" \
  -v "$raiz/infra/postgres/$init:/docker-entrypoint-initdb.d/10-init-servicio.sh:ro,z" \
  $(for e in "${extras[@]}"; do printf -- '-v %s:/docker-entrypoint-initdb.d/%s:ro,z ' "$raiz/infra/postgres/$e" "$e"; done) \
  -e POSTGRES_PASSWORD_FILE=/run/secrets/pg_super -e DB_NAME="$base" -e SVC_ROLE="$svc" -e MIG_ROLE="$mig" "$imagen" >/dev/null
# Ejecuta una orden de PostgreSQL leyendo la contraseña DENTRO del contenedor: nunca pasa por la lista de procesos del host.
con_clave(){ local c="$1"; shift; podman exec -i "$c" sh -c 'PGPASSWORD=$(cat /run/secrets/pg_super) exec "$@"' sh "$@"; }
listo=0
for _ in $(seq 60); do
  # El arranque de la imagen reinicia el servidor tras el init: se espera a que acepte conexiones a la base final.
  if con_clave "$ct" psql -h 127.0.0.1 -U postgres -d "$base" -Atc "select 1" >/dev/null 2>&1; then listo=$((listo + 1)); [ "$listo" -ge 3 ] && break; else listo=0; fi
  sleep 1
done
[ "$listo" -ge 3 ] || { echo "FALLA  el PostgreSQL desechable no arrancó"; exit 1; }
psql_en(){ con_clave "$ct" psql -At -v ON_ERROR_STOP=1 -h 127.0.0.1 -U postgres -d "$base" "$@"; }

# 3. Descifrar (falla si la clave es otra o el archivo se alteró: GPG comprueba la integridad) y restaurar.
gpg --batch --quiet --pinentry-mode loopback --passphrase-file "$clave" --decrypt "$archivo" \
  | con_clave "$ct" pg_restore -h 127.0.0.1 -U postgres -d "$base" --exit-on-error --clean --if-exists \
  || { echo "FALLA  no se pudo descifrar o restaurar el respaldo"; exit 1; }

# 4. Mismas filas por tabla que al respaldar.
psql_en -c "select format('select %L || ''='' || count(*) from %I.%I;', table_name, table_schema, table_name) from information_schema.tables where table_schema='$base' and table_type='BASE TABLE' order by 1" \
  | psql_en | sort > "$archivo.restaurado"
trap - EXIT
if diff -u "$archivo.conteos" "$archivo.restaurado"; then
  rm -f "$archivo.restaurado"; limpiar
  echo "OK     $base restaurado en un PostgreSQL desechable: $(wc -l < "$archivo.conteos") tablas con las mismas filas"
else
  limpiar
  echo "FALLA  las filas restauradas difieren de las del respaldo (detalle arriba; copia en $archivo.restaurado)"; exit 1
fi
