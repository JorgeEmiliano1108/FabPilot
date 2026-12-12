#!/bin/bash
# Avisos de mantenimiento por fecha de compra (ADR 0062, RF-19).
# Es una tarea de mantenimiento sobre TODAS las PYMES, no un servicio de una PYME:
# usa el rol de migraciones, igual que depurar-logs.sh y limpiar-tokens.sh.
# Contenedor de un solo uso, sin red externa, raíz de solo lectura, secretos sobre tmpfs.
set -euo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
podman run --rm --network datos-nucleo --read-only --cap-drop=ALL \
  --security-opt no-new-privileges --tmpfs /tmp --tmpfs /run/secrets \
  --secret django_secret_key,target=/run/secrets/django_secret_key \
  --secret pg_nucleo_mig,target=/run/secrets/db_password \
  -e DJANGO_SECRET_KEY_FILE=/run/secrets/django_secret_key \
  -e DB_HOST=postgres-nucleo -e DB_NAME=nucleo \
  -e DB_USER=migraciones_nucleo -e DB_PASSWORD_FILE=/run/secrets/db_password \
  localhost/fabpilot-nucleo:dev python manage.py generar_notificaciones_mantenimiento
