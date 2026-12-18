#!/bin/bash
# Limpieza periódica de la lista negra de refresh caducados (DT-73, ADR 0008) y de los jti de servicio vencidos (DT-97).
# Usa el rol de MIGRACIONES: el usuario de la aplicación no tiene DELETE y no debe tenerlo (PL-08/09).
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
  localhost/fabpilot-nucleo:dev sh -c 'python manage.py flushexpiredtokens && python manage.py depurar_jti'
