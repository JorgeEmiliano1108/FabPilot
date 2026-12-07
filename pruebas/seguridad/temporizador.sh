#!/bin/bash
# WP-04 (ADR 0014/0055): el lote lo dispara un temporizador externo, nunca un bucle dentro de C-05,
# y el disparo exige una clave compartida montada como secreto. No arranca contenedores.
# Uso: pruebas/seguridad/temporizador.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
fallos=0
ok(){ echo "OK     $1"; }
mal(){ echo "FALLA  $1"; fallos=$((fallos + 1)); }

timer="$raiz/infra/quadlet/ms-prediccion.timer"
[ -f "$timer" ] && ok "existe la unidad de temporizador" || { mal "falta ms-prediccion.timer"; exit 1; }
grep -q 'OnCalendar=\*:0/15' "$timer" && ok "cadencia de 15 minutos" || mal "sin OnCalendar=*:0/15"
grep -q 'Persistent=true' "$timer" && ok "Persistent=true (no pierde un disparo al reiniciar)" || mal "sin Persistent=true"
grep -q 'Unit=ms-prediccion-lote.service' "$timer" && ok "dispara la unidad one-shot" || mal "no apunta a ms-prediccion-lote.service"

lote="$raiz/infra/quadlet/ms-prediccion-lote.container"
grep -q 'Exec=python -m ms_prediccion.disparador' "$lote" && ok "el one-shot llama al disparador" || mal "sin Exec del disparador"
grep -q 'WantedBy=' "$lote" && mal "el one-shot no debe activarse solo" || ok "el one-shot no se activa solo"
grep -q 'Secret=lote_clave,type=mount' "$lote" && ok "clave de lote montada como secreto" || mal "sin secreto lote_clave"

servicio="$raiz/infra/quadlet/ms-prediccion.container"
grep -q 'Environment=LOTE_CLAVE_FILE=/run/secrets/lote_clave' "$servicio" && ok "C-05 lee la clave desde archivo" || mal "C-05 no lee LOTE_CLAVE_FILE"

if grep -R -nE 'sleep\(|while True|schedule' "$raiz/servicios/ms-prediccion/src" >/dev/null; then
  mal "hay un bucle de temporización dentro de C-05"
else
  ok "C-05 no lleva bucle propio"
fi

if [ "$fallos" -eq 0 ]; then echo "temporizador: todo en orden"; else echo "temporizador: $fallos fallo(s)"; exit 1; fi
