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

# A02/A03:2025: Render da las variables a TODO el contenedor. Cada proceso recibe
# solo su clave privada, en un archivo 0600, y la variable original desaparece.
umask 077
for cuenta in 01 02 03; do
  variable="JWT_SA_${cuenta}_PRIVADA"
  eval "valor=\${$variable:-}"
  if [ -n "$valor" ]; then
    printf '%s\n' "$valor" > "/tmp/jwt_sa${cuenta}_privada"
    unset "$variable"
  fi
done

cd /app/nucleo
# Render Free no ofrece un segundo usuario de BD: el demo migra con svc_django.
# En Podman (producción) el seam real usa migraciones_nucleo (ver migrar-nucleo.sh).
python manage.py migrate --noinput
# R-05: el Vigilante de la demo nace con la misma clave de demo (secreto del dashboard).
python manage.py crear_vigilante
# R-05: deja solo técnico, admin de la PYME y vigilante; falla cerrado si hay una cuenta no demo.
python manage.py depurar_usuarios_demo || echo "AVISO: no se pudieron depurar los usuarios demo" >&2
# Demo (ADR 0040): solo si DEMO_CLAVE existe en el entorno. Idempotente; antes de notificaciones
# para que las máquinas sembradas existan cuando se generen los avisos de mantenimiento.
# `--si-crecio` decide por conteos reales, sin depender de variables del dashboard:
# si el sembrador dejó Alertas de más, restablece; si no, solo re-siembra sin borrar nada.
python manage.py limpiar_demo --si-crecio || echo "AVISO: no se pudo preparar la demo" >&2
if ! python manage.py generar_notificaciones_mantenimiento; then
  echo "AVISO: no se generaron Notificaciones de Mantenimiento sugerido; la campana puede estar vacía" >&2
fi

gunicorn config.wsgi \
  --bind "0.0.0.0:${PORT}" \
  --timeout 30 \
  --workers 1 \
  --worker-tmp-dir /tmp \
  --no-control-socket \
  --access-logfile - &
GUNICORN_PID=$!

# C-05 firma como SA-03 ante C-03 y como SA-01 ante C-04; ninguna otra privada.
env JWT_SA_01_PRIVADA_FILE=/tmp/jwt_sa01_privada JWT_SA_03_PRIVADA_FILE=/tmp/jwt_sa03_privada \
  /venvs/prediccion/bin/python -m uvicorn ms_prediccion.arranque.principal:crear_app \
  --factory --host 127.0.0.1 --port 8001 --no-server-header &

# C-04 firma solo como SA-02.
env JWT_SA_02_PRIVADA_FILE=/tmp/jwt_sa02_privada \
  /venvs/agentes/bin/python -m uvicorn ms_agentes.arranque.principal:crear_app \
  --factory --host 127.0.0.1 --port 8002 --no-server-header &

# El sembrador de C-05 NO corre en Render (ADR-0040 enmendada): guardaba su idempotencia
# en /tmp y creaba una Alerta por reinicio. La evidencia viva queda en la suite local de
# `ms_prediccion`; Render muestra el conjunto curado sembrado por C-03.
# `/app/sembrar-demo.sh` sigue disponible para ejecución manual/local.

wait "$GUNICORN_PID"
