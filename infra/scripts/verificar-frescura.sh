#!/bin/bash
# Frescura del pipeline de predicción (ND-04, rebanada 09).
# Tarea de mantenimiento sobre TODAS las PYMES: usa el rol de migraciones para la base del
# núcleo, y SA-01/SA-02 para preguntar a C-06 y C-05. Contenedor de un solo uso, sin red
# externa, raíz de solo lectura y secretos sobre tmpfs.
set -euo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
podman run --rm --network app.network --network datos-nucleo.network --read-only --cap-drop=ALL \
  --security-opt no-new-privileges --tmpfs /tmp --tmpfs /run/secrets \
  --secret django_secret_key,target=/run/secrets/django_secret_key \
  --secret pg_nucleo_mig,target=/run/secrets/db_password \
  --secret jwt_sa01_privada,target=/run/secrets/jwt_sa01_privada \
  --secret jwt_sa02_privada,target=/run/secrets/jwt_sa02_privada \
  --secret fabpilot_ca,target=/run/secrets/ca.crt \
  -e DJANGO_SECRET_KEY_FILE=/run/secrets/django_secret_key \
  -e DB_HOST=postgres-nucleo -e DB_NAME=nucleo \
  -e DB_USER=migraciones_nucleo -e DB_PASSWORD_FILE=/run/secrets/db_password \
  -e JWT_SA_01_PRIVADA_FILE=/run/secrets/jwt_sa01_privada \
  -e JWT_SA_02_PRIVADA_FILE=/run/secrets/jwt_sa02_privada \
  -e CA_CERT_FILE=/run/secrets/ca.crt \
  -e URL_TELEMETRIA=https://ms-telemetria:8000 -e URL_PREDICCION=https://ms-prediccion:8000 \
  localhost/fabpilot-nucleo:dev python manage.py verificar_frescura
