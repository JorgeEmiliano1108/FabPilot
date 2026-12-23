#!/bin/bash
# D-30 / DT-39: RPO 24 h y RTO 4 h con respaldo programado, cifrado y verificable.
# Comprueba la declaración del temporizador, la cobertura de las cuatro bases y la retención.
set -euo pipefail
raiz=$(cd "$(dirname "$0")/../.." && pwd)
fallo=0
f(){ echo "FALLA: $*" >&2; fallo=1; }
ok(){ echo "OK     $*"; }

timer="$raiz/infra/quadlet/fabpilot-respaldo.timer"
servicio="$raiz/infra/quadlet/fabpilot-respaldo.service"
respaldar="$raiz/infra/scripts/respaldar.sh"
restaurar="$raiz/infra/scripts/restaurar.sh"
[ -f "$timer" ] || { f "falta fabpilot-respaldo.timer"; exit 1; }
[ -f "$servicio" ] || f "falta fabpilot-respaldo.service"

grep -q '^OnCalendar=' "$timer" && ok "el respaldo tiene calendario" || f "sin OnCalendar"
grep -q '^Persistent=true' "$timer" && ok "Persistent=true (no se pierde si el equipo estaba apagado)" || f "falta Persistent=true"
grep -q '^Unit=fabpilot-respaldo.service' "$timer" || f "el temporizador no apunta al servicio"
grep -q 'respaldar.sh' "$servicio" || f "el servicio no ejecuta respaldar.sh"
grep -q '^Type=oneshot' "$servicio" || f "el servicio no es oneshot"

# Cobertura: ninguna base con datos reales puede quedar fuera del RPO.
if grep -q 'RESPALDO_BASES:-nucleo telemetria riesgo conocimiento' "$respaldar"; then
  ok "las cuatro bases entran en el respaldo por defecto"
else
  f "el respaldo por defecto no cubre riesgo y conocimiento"
fi

# Retención declarada y aplicada.
grep -q 'RESPALDO_RETENCION_DIAS:-7' "$respaldar" && ok "retención de 7 copias diarias" || f "sin retención diaria"
grep -q 'RESPALDO_RETENCION_SEMANAS:-4' "$respaldar" && ok "retención de 4 semanales" || f "sin retención semanal"
grep -q 'limpiar_antiguos' "$respaldar" || f "la retención no se aplica"

# Restauración: cada base usa su init real y su par de roles.
for texto in 'migraciones_riesgo' 'mig_conocimiento' 'init-riesgo.sh' '20-conocimiento.sh'; do
  grep -q "$texto" "$restaurar" || f "restaurar.sh no contempla $texto"
done
for base in nucleo telemetria riesgo conocimiento; do
  grep -q "$base" "$restaurar" || f "restaurar.sh no conoce la base $base"
done

# DT-39: la contraseña se lee DENTRO del contenedor; en `podman exec -e` quedaba a la vista en la lista de procesos.
if grep -qE 'PGPASSWORD="?\$pw' "$respaldar" "$restaurar"; then
  f "respaldar.sh o restaurar.sh pasan la contraseña de PostgreSQL por argv"
else
  ok "la contraseña de PostgreSQL no pasa por argv"
fi

# Sin secretos ni respaldos en claro dentro del repositorio.
if grep -R -n -E 'PGDMP|BEGIN PGP MESSAGE' "$raiz" --exclude-dir=.git --exclude-dir=.venv --exclude-dir=__pycache__ 2>/dev/null | grep -v '/pruebas/' | head -1; then
  f "hay material de respaldo versionado"
else
  ok "no hay respaldos versionados"
fi

# DT-127: la retención cuenta DÍAS, no copias. Varios respaldos manuales en un día (cada despliegue hace uno) no pueden
# echar los días anteriores. Se ejecuta respaldar.sh sobre un directorio desechable con `podman` y `gpg` falsos.
d=$(mktemp -d); trap 'rm -rf "$d"' EXIT
mkdir -p "$d/bin" "$d/copias"
printf '#!/bin/sh\nexit 0\n' >"$d/bin/podman"
printf '#!/bin/sh\nwhile [ $# -gt 0 ]; do [ "$1" = -o ] && { cat >"$2"; exit 0; }; shift; done\n' >"$d/bin/gpg"
chmod +x "$d"/bin/*
copia(){ : >"$d/copias/nucleo-$1.dump.gpg"; }
for dia in 01 02 03 04 05 06; do copia "202601${dia}T020000Z"; done
for hora in 09 10 11 12 13 14; do copia "20260107T${hora}0000Z"; done
if PATH="$d/bin:$PATH" RESPALDO_DIR="$d/copias" RESPALDO_CLAVE="$d/clave" RESPALDO_BASES=nucleo RESPALDO_RETENCION_SEMANAS=0 \
     bash "$respaldar" >/dev/null 2>&1; then
  dias=$(ls "$d/copias" | sed -nE 's/^nucleo-([0-9]{8})T.*\.dump\.gpg$/\1/p' | sort -u | wc -l)
  del7=$(ls "$d/copias"/nucleo-20260107T*.dump.gpg 2>/dev/null | wc -l)
  [ "$dias" -eq 7 ] && ok "se conservan 7 días distintos" || f "se conservan $dias días, no 7"
  [ "$del7" -eq 6 ] && ok "no se borra ninguna copia de un día conservado" || f "quedan $del7 de 6 copias del mismo día"
  [ ! -e "$d/copias/nucleo-20260101T020000Z.dump.gpg" ] && ok "el octavo día se retira" || f "no retira el día que sobra"
else
  f "respaldar.sh falló con los dobles"
fi

[ "$fallo" -eq 0 ] && echo "OK: respaldo programado con RPO 24 h y retención verificable"
exit "$fallo"
