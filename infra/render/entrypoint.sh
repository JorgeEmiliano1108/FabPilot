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
# Demo (ADR 0040): solo si DEMO_CLAVE existe en el entorno. Idempotente; antes de notificaciones
# para que las máquinas sembradas existan cuando se generen los avisos de mantenimiento.
# LIMPIAR_DEMO=true se usa UN deploy para borrar el crecimiento acumulado y re-sembrar el
# conjunto curado; después se retira y el arranque solo re-siembra sin borrar nada.
if [ "${LIMPIAR_DEMO:-false}" = "true" ]; then
  python manage.py limpiar_demo || echo "AVISO: no se pudo restablecer la demo" >&2
else
  python manage.py sembrar_demo || echo "AVISO: no se pudo sembrar la demo" >&2
fi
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

# El sembrador vive dentro del contenedor: es el único sitio donde 8001/8002 son alcanzables.
if [ "${SIMULAR_DEMO:-false}" = "true" ]; then
  sleep 5
  /app/sembrar-demo.sh --semilla 42 || echo "AVISO: el sembrador no completó la simulación" >&2
fi

wait "$GUNICORN_PID"
