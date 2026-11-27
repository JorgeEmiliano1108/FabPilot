#!/bin/sh
# Render Free usa un solo puerto público. Los servicios internos escuchan en loopback.
set -eu

PORT="${PORT:-10000}"

# Render inyecta secretos como variables de entorno, no como archivos (ADR 0028 prevé
# montajes Podman). Materializamos la clave de NIM en un archivo solo para el usuario
# del contenedor y el código sigue leyéndola por NIM_API_KEY_FILE, nunca por entorno.
if [ -n "${NIM_API_KEY:-}" ]; then
  umask 077
  printf '%s\n' "$NIM_API_KEY" > /tmp/nim_api_key
  unset NIM_API_KEY
  export NIM_API_KEY_FILE=/tmp/nim_api_key
fi

cd /app/nucleo
# Render Free no ofrece un segundo usuario de BD: el demo migra con svc_django.
# En Podman (producción) el seam real usa migraciones_nucleo (ver migrar-nucleo.sh).
python manage.py migrate --noinput
if ! python manage.py generar_notificaciones_mantenimiento; then
  echo "AVISO: no se generaron Notificaciones de Mantenimiento sugerido; la campana puede estar vacía" >&2
fi

gunicorn config.wsgi \
  --bind "0.0.0.0:${PORT}" \
  --workers 1 \
  --worker-tmp-dir /tmp \
  --no-control-socket \
  --access-logfile - &
GUNICORN_PID=$!

/venvs/prediccion/bin/python -m uvicorn ms_prediccion.arranque.principal:crear_app \
  --factory --host 127.0.0.1 --port 8001 --no-server-header &

/venvs/agentes/bin/python -m uvicorn ms_agentes.arranque.principal:crear_app \
  --factory --host 127.0.0.1 --port 8002 --no-server-header &

wait "$GUNICORN_PID"
