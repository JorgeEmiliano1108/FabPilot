#!/bin/bash
# Las tareas programadas esperan a que su base o servicio esté SANO, no solo iniciado (DT-39, ADR 0055). Con Persistent=true, si el equipo
# estuvo apagado, todas se disparan al encenderlo: sin esta espera el respaldo del 2026-12-24 no se hizo. No arranca contenedores.
# Uso: pruebas/seguridad/orden_de_arranque.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"; q="$raiz/infra/quadlet"
fallos=0
source "$raiz/pruebas/lib/comun.sh"

espera(){ # unidad, dependencias…
  local unidad="$1" d; shift
  for d in "$@"; do
    grep -qE "^After=(.* )?$d\.service( |$)" "$q/$unidad" && ok "$unidad espera a $d" || mal "$unidad no espera a $d"
    grep -q '^Notify=healthy' "$q/$d.container" || mal "$d se da por iniciado antes de estar sano (falta Notify=healthy)"
  done
}
espera fabpilot-respaldo.service postgres-nucleo postgres-telemetria postgres-riesgo postgres-conocimiento
espera ms-prediccion-lote.container ms-prediccion
espera verificar-frescura.service ms-prediccion ms-telemetria postgres-nucleo
for tarea in limpiar-tokens depurar-logs generar-notificaciones; do espera "$tarea.service" postgres-nucleo; done

# Un temporizador que espera a un servicio cierra un ciclo (timers.target va antes que los servicios) y systemd lo descarta al arrancar:
# el 2026-12-24 el riesgo dejó de evaluarse así. La espera va en la tarea, nunca en el .timer.
for t in "$q"/*.timer; do
  grep -qE '^(After|Requires|BindsTo)=' "$t" && mal "$(basename "$t") depende de un servicio: systemd lo descarta al arrancar" || ok "$(basename "$t") no cierra ciclos"
done

if [ "$fallos" -eq 0 ]; then echo "orden de arranque: todo en orden"; else echo "orden de arranque: $fallos fallo(s)"; exit 1; fi
