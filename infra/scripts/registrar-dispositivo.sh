#!/bin/bash
# Da de alta un dispositivo (SA-05) en C-08 y muestra su token UNA vez. Uso: registrar-dispositivo.sh sim-01 <pyme_id> <maquina_id>
set -euo pipefail
exec podman run --rm --network datos-telemetria --read-only --cap-drop=ALL --security-opt no-new-privileges --tmpfs /tmp --tmpfs /run/secrets \
  --secret pg_telemetria_svc,target=/run/secrets/db_password \
  -e DB_HOST=postgres-telemetria -e DB_NAME=telemetria -e DB_USER=svc_telemetria -e DB_PASSWORD_FILE=/run/secrets/db_password \
  localhost/fabpilot-ms-telemetria:dev python -m ms_telemetria.arranque.cli registrar-dispositivo --id "$1" --pyme "$2" --maquina "$3"
