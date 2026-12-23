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
# RPO 24 h (D-30): las cuatro bases con datos reales. Antes solo nucleo y telemetria,
# así que un reinicio podía perder riesgo y conocimiento sin que nadie lo notara.
bases=(${RESPALDO_BASES:-nucleo telemetria riesgo conocimiento})
# Retención: todas las copias de los 7 últimos días con respaldo + una de cada lunes durante 4 semanas.
retencion_dias="${RESPALDO_RETENCION_DIAS:-7}"
retencion_semanas="${RESPALDO_RETENCION_SEMANAS:-4}"
command -v gpg >/dev/null || { echo "FALLA  hace falta gpg"; exit 1; }

umask 077
mkdir -p -m 700 "$destino"
if [ ! -f "$clave" ]; then
  mkdir -p -m 700 "$(dirname "$clave")"
  head -c 33 /dev/urandom | base64 | tr -d '\n=+/' > "$clave"
  echo "creada la clave de cifrado en $clave: guarda una copia APARTE de los respaldos"
fi
chmod 600 "$clave"

# Ejecuta una orden de PostgreSQL leyendo la contraseña DENTRO del contenedor: nunca pasa por la lista de procesos del host.
con_clave(){ local c="$1"; shift; podman exec -i "$c" sh -c 'PGPASSWORD=$(cat /run/secrets/pg_super) exec "$@"' sh "$@"; }

sello="$(date -u +%Y%m%dT%H%M%SZ)"
for b in "${bases[@]}"; do
  ct="postgres-$b"
  podman container exists "$ct" || { echo "FALLA  no existe el contenedor $ct"; exit 1; }
  salida="$destino/$b-$sello.dump.gpg"
  psql_en(){ con_clave "$ct" psql -At -v ON_ERROR_STOP=1 -h 127.0.0.1 -U postgres -d "$b" "$@"; }
  con_clave "$ct" pg_dump -h 127.0.0.1 -U postgres -d "$b" -Fc \
    | gpg --batch --yes --quiet --pinentry-mode loopback --symmetric --cipher-algo AES256 --passphrase-file "$clave" -o "$salida.parcial"
  mv "$salida.parcial" "$salida"
  # Filas por tabla, justo después del volcado (sin datos). En un sistema con tráfico puede diferir en lo escrito entre ambos pasos.
  psql_en -c "select format('select %L || ''='' || count(*) from %I.%I;', table_name, table_schema, table_name) from information_schema.tables where table_schema='$b' and table_type='BASE TABLE' order by 1" \
    | psql_en | sort > "$salida.conteos"
  ( cd "$destino" && sha256sum "$(basename "$salida")" > "$(basename "$salida").sha256" )
  echo "OK     $b: $salida ($(wc -c < "$salida") bytes, $(wc -l < "$salida.conteos") tablas)"
done

# Retención (DT-127): conserva las copias de los N días más recientes y una del lunes de las últimas M semanas. Cuenta días, no copias.
limpiar_antiguos(){
  local base="$1" f sello semana dia guardar
  local -A semanas_vistas=() dias_vistos=()
  for f in $(ls -1 "$destino/$base"-*.dump.gpg 2>/dev/null | sort -r); do
    guardar=0
    sello="$(basename "$f" | sed -E "s/^$base-([0-9]{8})T.*/\1/")"
    dias_vistos["$sello"]=1
    [ "${#dias_vistos[@]}" -le "$retencion_dias" ] && guardar=1
    semana="$(date -d "$sello" +%G-%V 2>/dev/null || true)"
    dia="$(date -d "$sello" +%u 2>/dev/null || true)"
    if [ "$dia" = 1 ] && [ -n "$semana" ] && [ -z "${semanas_vistas[$semana]:-}" ] \
       && [ "${#semanas_vistas[@]}" -lt "$retencion_semanas" ]; then
      semanas_vistas["$semana"]=1
      guardar=1
    fi
    if [ "$guardar" -eq 0 ]; then
      rm -f "$f" "$f.sha256" "$f.conteos"
      echo "OK     $base: retirada la copia antigua $(basename "$f")"
    fi
  done
}
for b in "${bases[@]}"; do limpiar_antiguos "$b"; done
