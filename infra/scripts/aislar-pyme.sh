#!/bin/bash
# DT-42 (SI-06): corta a una PYME durante un incidente, en el núcleo (personas, sesiones y servicios) y en C-06 (dispositivos).
# Actúa sobre los contenedores en marcha. Guía: docs/seguridad/respuesta-a-incidentes.md.
# Uso: aislar-pyme.sh <pyme_id>
#      aislar-pyme.sh <pyme_id> --levantar [id_de_dispositivo ...]   (solo se reactivan los que nombres)
set -euo pipefail
NUCLEO=${NUCLEO:-django}; TELEMETRIA=${TELEMETRIA:-ms-telemetria}; PODMAN=${PODMAN:-podman}
pyme=${1:-}; [[ "$pyme" =~ ^[1-9][0-9]*$ ]] || { echo "Uso: $0 <pyme_id> [--levantar [dispositivo ...]]" >&2; exit 2; }
shift
cli(){ "$PODMAN" exec "$TELEMETRIA" python -m ms_telemetria.arranque.cli "$@"; }

if [ $# -eq 0 ]; then
  "$PODMAN" exec "$NUCLEO" python manage.py aislar_pyme "$pyme"
  ids=$(cli retirar-de-pyme --pyme "$pyme") || { echo "FALLA  las personas quedaron fuera, pero NO se pudieron retirar los dispositivos" >&2; exit 1; }
  echo "Dispositivos retirados: ${ids:-ninguno}"
  [ -z "$ids" ] || echo "Para restablecer: $0 $pyme --levantar $ids"
elif [ "$1" = --levantar ]; then
  shift
  "$PODMAN" exec "$NUCLEO" python manage.py aislar_pyme "$pyme" --levantar
  [ $# -eq 0 ] || echo "Dispositivos reactivados: $(cli reactivar --pyme "$pyme" --id "$@")"
else
  echo "Opción desconocida: $1" >&2; exit 2
fi
