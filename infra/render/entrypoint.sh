#!/bin/sh
# Render Free usa un solo puerto público. Los servicios internos escuchan en loopback.
set -eu

PORT="${PORT:-10000}"

# WP-07 / DT-83: Render inyecta secretos como variables, pero la clave de NIM NO se materializa
# en un archivo. Se entrega a C-04 por un pipe en memoria (`/dev/stdin`) y la variable desaparece
# antes de arrancar el proceso. Así no hay rastro en /tmp, en dump de disco ni en `ps`.
# El código sigue leyendo NIM_API_KEY_FILE; en Podman ese archivo es un secreto montado (ADR 0028).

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
# Demo (ADR 0040): todo lo de aquí solo existe si DEMO_CLAVE está en el entorno. Un despliegue con
# clientes NO define esa variable y arranca sin cuentas ni datos de demostración.
if [ -n "${DEMO_CLAVE:-}" ]; then
  # R-05: el Administrador de la demo usa la misma clave de demo (secreto del dashboard).
  python manage.py crear_administrador
  # Deja solo las cuentas del Técnico y del Administrador (ADR 0068); falla cerrado si hay una cuenta no demo.
  python manage.py depurar_usuarios_demo || echo "AVISO: no se pudieron depurar los usuarios demo" >&2
  # Idempotente; antes de notificaciones para que las máquinas sembradas existan al generar los avisos.
  # `--si-crecio` decide por conteos reales: si hay Alertas de más, restablece; si no, solo re-siembra.
  python manage.py limpiar_demo --si-crecio || echo "AVISO: no se pudo preparar la demo" >&2
fi
if ! python manage.py generar_notificaciones_mantenimiento; then
  echo "AVISO: no se generaron Notificaciones de Mantenimiento sugerido; la campana puede estar vacía" >&2
fi
# Render no tiene temporizadores (en Podman es generar-notificaciones.timer): se repite cada día
# mientras el servicio siga despierto.
(
  while sleep "${INTERVALO_AVISOS_SEGUNDOS:-86400}"; do
    python manage.py generar_notificaciones_mantenimiento || echo "AVISO: falló la generación diaria de avisos" >&2
  done
) &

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

# C-04 firma solo como SA-02. La clave NIM llega por stdin (pipe), nunca por /tmp ni por entorno.
arrancar_agentes() {
  exec /venvs/agentes/bin/python -m uvicorn ms_agentes.arranque.principal:crear_app \
    --factory --host 127.0.0.1 --port 8002 --no-server-header
}
if [ -n "${NIM_API_KEY:-}" ]; then
  clave_nim="$NIM_API_KEY"   # variable local del shell: NO se exporta al hijo
  unset NIM_API_KEY          # antes de hacer fork, para que el proceso no herede la clave
  printf '%s\n' "$clave_nim" | JWT_SA_02_PRIVADA_FILE=/tmp/jwt_sa02_privada NIM_API_KEY_FILE=/dev/stdin arrancar_agentes &
  unset clave_nim
else
  unset NIM_API_KEY
  JWT_SA_02_PRIVADA_FILE=/tmp/jwt_sa02_privada NIM_API_KEY_FILE=/dev/null arrancar_agentes &
fi

# El sembrador de C-05 NO corre en Render (ADR-0040 enmendada): guardaba su idempotencia
# en /tmp y creaba una Alerta por reinicio. La evidencia viva queda en la suite local de
# `ms_prediccion`; Render muestra el conjunto curado sembrado por C-03.
# `/app/sembrar-demo.sh` sigue disponible para ejecución manual/local.

wait "$GUNICORN_PID"
