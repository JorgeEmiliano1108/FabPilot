#!/bin/bash
# Respaldo y restauración (DT-39, P-S20 [propuesto]; ISO/IEC 25012 recuperabilidad; A02:2025). Contra la pila VIVA, solo lectura: respalda las
# dos bases a un directorio temporal y comprueba:
#  1. los archivos existen, con modo 0600 en un directorio 0700, y llevan hash;
#  2. están cifrados: no empiezan con la firma de `pg_dump` (PGDMP) y no contienen el nombre de ninguna tabla;
#  3. una clave distinta no los descifra;
#  4. un archivo alterado se rechaza antes de restaurar;
#  5. el simulacro de restauración deja las mismas filas por tabla en las dos bases;
#  6. si las filas no coinciden, el simulacro lo detecta (control negativo);
#  7. no queda ningún contenedor desechable.
# Necesita Podman, gpg y la pila arriba. Uso: pruebas/seguridad/respaldo.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
fallos=0; ok(){ echo "OK     $1"; }; mal(){ echo "FALLA  $1"; fallos=$((fallos + 1)); }
d="$(mktemp -d)"; trap 'rm -rf "$d"' EXIT
export RESPALDO_DIR="$d/r" RESPALDO_CLAVE="$d/clave"

"$raiz/infra/scripts/respaldar.sh" >"$d/salida" 2>&1 && ok "respaldar.sh termina en 0" || { mal "respaldar.sh falló: $(tail -2 "$d/salida")"; exit 1; }

# 1. Archivos y modos.
[ "$(stat -c %a "$d/r")" = 700 ] && ok "el directorio de respaldos es 0700" || mal "el directorio de respaldos no es 0700"
[ "$(stat -c %a "$d/clave")" = 600 ] && ok "la clave es 0600" || mal "la clave no es 0600"
for b in nucleo telemetria; do
  f=$(ls "$d"/r/"$b"-*.dump.gpg 2>/dev/null | head -1)
  [ -n "$f" ] || { mal "$b: no hay respaldo"; continue; }
  [ "$(stat -c %a "$f")" = 600 ] && [ -s "$f.conteos" ] && [ -s "$f.sha256" ] && ok "$b: respaldo 0600 con .conteos y .sha256" || mal "$b: faltan modo 0600, .conteos o .sha256"
  # 2. Cifrado.
  [ "$(head -c 5 "$f")" != PGDMP ] && ok "$b: no empieza con PGDMP" || mal "$b: el respaldo está sin cifrar"
  tabla=$(head -1 "$f.conteos" | cut -d= -f1)
  if grep -aq "$tabla" "$f"; then mal "$b: el nombre de una tabla ($tabla) aparece en claro"; else ok "$b: ningún nombre de tabla en claro"; fi
  # 3. Otra clave no descifra.
  echo "otra-clave" > "$d/otra"
  if gpg --batch --quiet --pinentry-mode loopback --passphrase-file "$d/otra" --decrypt "$f" >/dev/null 2>&1; then mal "$b: una clave distinta descifró el respaldo"; else ok "$b: una clave distinta no lo descifra"; fi
done

n=$(ls "$d"/r/nucleo-*.dump.gpg | head -1); t=$(ls "$d"/r/telemetria-*.dump.gpg | head -1)

# 4. Archivo alterado: se rechaza antes de restaurar.
cp "$n" "$d/nucleo-alterado.dump.gpg"; cp "$n.conteos" "$d/nucleo-alterado.dump.gpg.conteos"; cp "$n.sha256" "$d/nucleo-alterado.dump.gpg.sha256"
sed -i "s/nucleo-[0-9TZ]*\.dump\.gpg/nucleo-alterado.dump.gpg/" "$d/nucleo-alterado.dump.gpg.sha256"
printf '\x00' | dd of="$d/nucleo-alterado.dump.gpg" bs=1 seek=300 conv=notrunc 2>/dev/null
if "$raiz/infra/scripts/restaurar.sh" "$d/nucleo-alterado.dump.gpg" >"$d/alt.out" 2>&1; then mal "un respaldo alterado se restauró"; else grep -q "no coincide" "$d/alt.out" && ok "un respaldo alterado se rechaza por su hash" || mal "se rechazó, pero no por el hash: $(tail -1 "$d/alt.out")"; fi

# 5. Simulacro de restauración en las dos bases.
for f in "$n" "$t"; do
  if "$raiz/infra/scripts/restaurar.sh" "$f" >"$d/res.out" 2>&1; then ok "$(tail -1 "$d/res.out" | sed "s/^OK *//")"; else mal "simulacro de $(basename "$f") falló: $(tail -3 "$d/res.out" | tr '\n' ' ')"; fi
done

# 6. Control negativo: un .conteos que no corresponde se detecta.
cp "$n" "$d/neg.dump.gpg"; cp "$n.sha256" "$d/neg.dump.gpg.sha256"; sed -i "s/nucleo-[0-9TZ]*\.dump\.gpg/neg.dump.gpg/" "$d/neg.dump.gpg.sha256"
awk -F= 'NR==1{print $1"="$2+1; next}{print}' "$n.conteos" > "$d/neg.dump.gpg.conteos"
mv "$d/neg.dump.gpg" "$d/nucleo-neg.dump.gpg"; mv "$d/neg.dump.gpg.conteos" "$d/nucleo-neg.dump.gpg.conteos"; mv "$d/neg.dump.gpg.sha256" "$d/nucleo-neg.dump.gpg.sha256"
sed -i "s/neg.dump.gpg/nucleo-neg.dump.gpg/" "$d/nucleo-neg.dump.gpg.sha256"
if "$raiz/infra/scripts/restaurar.sh" "$d/nucleo-neg.dump.gpg" >"$d/neg.out" 2>&1; then mal "el simulacro no vio una diferencia de filas"; else grep -q "difieren" "$d/neg.out" && ok "el simulacro detecta una tabla con filas distintas" || mal "falló, pero no por las filas: $(tail -1 "$d/neg.out")"; fi

# 7. Sin restos.
restos=$(podman ps -a --format '{{.Names}}' | grep -c '^pg-restaurado-' || true)
[ "$restos" = 0 ] && ok "no queda ningún contenedor desechable" || mal "quedan $restos contenedores pg-restaurado-*"

if [ "$fallos" -eq 0 ]; then echo "respaldo: todo en orden"; else echo "respaldo: $fallos fallo(s)"; exit 1; fi
