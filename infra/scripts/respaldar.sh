#!/bin/bash
# Respaldo cifrado de las bases de datos (DT-39; ISO/IEC 25012 recuperabilidad; SI-03).
# Para cada base (nucleo, telemetria): `pg_dump` en formato personalizado, cifrado con GPG (AES-256, con comprobación de integridad) y guardado
# FUERA del contenedor y del repositorio. Junto a cada respaldo deja `.sha256` y `.conteos` (filas por tabla, sin datos) para el simulacro de
# restauración (`restaurar.sh`). No detiene ni modifica nada: solo lee.
#   RESPALDO_DIR    destino (por defecto ~/respaldos-fabpilot, modo 0700)
#   RESPALDO_CLAVE  archivo con la frase de cifrado (por defecto ~/.config/fabpilot/respaldo.clave, modo 0600). Si no existe se crea.
# GUARDA LA CLAVE APARTE de los respaldos: sin ella no se pueden restaurar, y junto a ellos no protege nada. RPO y RTO: D-30 (por fijar).
set -euo pipefail
destino="${RESPALDO_DIR:-$HOME/respaldos-fabpilot}"
clave="${RESPALDO_CLAVE:-${XDG_CONFIG_HOME:-$HOME/.config}/fabpilot/respaldo.clave}"
bases=(${RESPALDO_BASES:-nucleo telemetria})
command -v gpg >/dev/null || { echo "FALLA  hace falta gpg"; exit 1; }

umask 077
mkdir -p -m 700 "$destino"
if [ ! -f "$clave" ]; then
  mkdir -p -m 700 "$(dirname "$clave")"
  head -c 33 /dev/urandom | base64 | tr -d '\n=+/' > "$clave"
  echo "creada la clave de cifrado en $clave: guarda una copia APARTE de los respaldos"
fi
chmod 600 "$clave"

sello="$(date -u +%Y%m%dT%H%M%SZ)"
for b in "${bases[@]}"; do
  ct="postgres-$b"
  podman container exists "$ct" || { echo "FALLA  no existe el contenedor $ct"; exit 1; }
  pw="$(podman exec "$ct" cat /run/secrets/pg_super)"
  salida="$destino/$b-$sello.dump.gpg"
  psql_en(){ podman exec -i -e PGPASSWORD="$pw" "$ct" psql -At -v ON_ERROR_STOP=1 -h 127.0.0.1 -U postgres -d "$b" "$@"; }
  podman exec -e PGPASSWORD="$pw" "$ct" pg_dump -h 127.0.0.1 -U postgres -d "$b" -Fc \
    | gpg --batch --yes --quiet --pinentry-mode loopback --symmetric --cipher-algo AES256 --passphrase-file "$clave" -o "$salida.parcial"
  mv "$salida.parcial" "$salida"
  # Filas por tabla, justo después del volcado (sin datos). En un sistema con tráfico puede diferir en lo escrito entre ambos pasos.
  psql_en -c "select format('select %L || ''='' || count(*) from %I.%I;', table_name, table_schema, table_name) from information_schema.tables where table_schema='$b' and table_type='BASE TABLE' order by 1" \
    | psql_en | sort > "$salida.conteos"
  ( cd "$destino" && sha256sum "$(basename "$salida")" > "$(basename "$salida").sha256" )
  echo "OK     $b: $salida ($(wc -c < "$salida") bytes, $(wc -l < "$salida.conteos") tablas)"
done
