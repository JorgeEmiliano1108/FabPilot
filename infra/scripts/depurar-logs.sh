#!/bin/bash
# Aplica la retención de logs del sistema con el usuario de migraciones (no el de servicio):
# svc_django solo inserta; el borrado es una tarea de mantenimiento (ADR 0042).
set -euo pipefail
exec podman run --rm --network datos-nucleo --read-only --cap-drop=ALL --security-opt no-new-privileges --tmpfs /tmp --tmpfs /run/secrets \
  --secret django_secret_key,target=/run/secrets/django_secret_key \
  --secret pg_nucleo_mig,target=/run/secrets/db_password \
  -e DJANGO_SECRET_KEY_FILE=/run/secrets/django_secret_key -e DB_HOST=postgres-nucleo -e DB_NAME=nucleo \
  -e DB_USER=migraciones_nucleo -e DB_PASSWORD_FILE=/run/secrets/db_password \
  localhost/fabpilot-nucleo:dev python manage.py depurar_logs --dias 7 --maximo 2000
