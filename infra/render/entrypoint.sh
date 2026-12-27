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
# Un solo proceso para migrar, sembrar la demo (solo con DEMO_CLAVE, ADR 0040) y generar los avisos:
# cada arranque de Django cuesta unos 16 s con 0,1 CPU.
python manage.py preparar_arranque
echo "arranque: base preparada"
unset ADMIN_INICIAL_CLAVE  # solo la usa la preparación: ningún servicio la hereda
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
  --access-logfile - \
  --logger-class nucleo_comun.acceso.RegistroDeAcceso &
GUNICORN_PID=$!

# Los otros servicios arrancan cuando el núcleo ya atiende: antes le disputaban la CPU. Con tope: si no
# responde, se sigue igual y la comprobación de salud de Render decide.
python - <<'PY' || echo "AVISO: el núcleo no respondió a tiempo; se arranca el resto" >&2
import os, sys, time, urllib.request
limite = time.monotonic() + 120
while time.monotonic() < limite:
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{os.environ.get('PORT', '10000')}/api/v1/salud", timeout=5)
        sys.exit(0)
    except OSError:
        time.sleep(1)
sys.exit(1)
PY
echo "arranque: el núcleo atiende"

# C-05 solo con PREDICCION_EN_RENDER=true: aquí no recibe Lecturas ni ejecuta su lote y ocupaba un tercio
# de la memoria. El panel de componentes lo muestra «sin datos».
if [ "${PREDICCION_EN_RENDER:-false}" = "true" ]; then
  # Firma como SA-03 ante C-03 y como SA-01 ante C-04; ninguna otra privada.
  env JWT_SA_01_PRIVADA_FILE=/tmp/jwt_sa01_privada JWT_SA_03_PRIVADA_FILE=/tmp/jwt_sa03_privada \
    /venvs/prediccion/bin/python -m uvicorn ms_prediccion.arranque.principal:crear_app \
    --factory --host 127.0.0.1 --port 8001 --no-server-header &
else
  rm -f /tmp/jwt_sa01_privada /tmp/jwt_sa03_privada  # nadie más las usa
fi

# C-04 solo con AGENTES_EN_RENDER=true (ADR 0069): el producto ya no propone compras, aquí no nacen Alertas
# nuevas (C-05 apagado) y la Conversación está desactivada. El panel de componentes lo muestra «sin datos».
if [ "${AGENTES_EN_RENDER:-false}" = "true" ]; then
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
else
  unset NIM_API_KEY
  rm -f /tmp/jwt_sa02_privada  # solo la usaba C-04
fi

# El sembrador de C-05 NO corre en Render (ADR-0040 enmendada): guardaba su idempotencia
# en /tmp y creaba una Alerta por reinicio. La evidencia viva queda en la suite local de
# `ms_prediccion`; Render muestra el conjunto curado sembrado por C-03.
# `/app/sembrar-demo.sh` sigue disponible para ejecución manual/local.

wait "$GUNICORN_PID"
