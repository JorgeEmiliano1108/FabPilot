#!/bin/bash
# Aplica las migraciones de C-08 con el usuario de migraciones (contenedor de un solo uso).
set -euo pipefail
exec podman run --rm --network datos-telemetria --read-only --cap-drop=ALL --security-opt no-new-privileges --tmpfs /tmp --tmpfs /run/secrets \
  --secret pg_telemetria_mig,target=/run/secrets/db_password \
  -e DB_HOST=postgres-telemetria -e DB_NAME=telemetria -e DB_USER=migraciones_telemetria -e DB_PASSWORD_FILE=/run/secrets/db_password \
  localhost/fabpilot-ms-telemetria:dev alembic upgrade head
