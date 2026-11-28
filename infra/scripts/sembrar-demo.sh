#!/bin/bash
# Sembrador de DEMOSTRACIÓN (NUNCA producción): crea 24 lecturas sintéticas en memoria,
# evalúa el lote y envía la alerta (SA-03) y el diagnóstico (SA-01) por los clientes reales.
# Los tokens se entregan por archivo (JWT_SA_0X_PRIVADA_FILE, Podman) o por variable
# (Render); este script no contiene secretos ni los imprime. Sin claves, falla cerrado.
set -euo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
export PYTHONPATH="$raiz/servicios/ms-prediccion/src${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONUNBUFFERED=1

# En Render los procesos internos escuchan en 127.0.0.1 (ADR 0040); en local, en 8000/8001.
# Dentro de la imagen Render el venv de prediccion existe y no hace falta que el llamador
# exporte FABPILOT_DESTINO: se detecta para no caer en el intérprete de núcleo (sin pydantic).
destino="${FABPILOT_DESTINO:-}"
if [ -z "$destino" ] && [ -x /venvs/prediccion/bin/python ]; then
  destino=render
fi
destino="${destino:-local}"
export FABPILOT_DESTINO="$destino"

if [ "$destino" = "render" ]; then
  export URL_NUCLEO="${URL_NUCLEO:-http://127.0.0.1:10000}"
  export URL_AGENTES="${URL_AGENTES:-http://127.0.0.1:8002}"
else
  export URL_NUCLEO="${URL_NUCLEO:-http://localhost:8000}"
  export URL_AGENTES="${URL_AGENTES:-http://localhost:8001}"
fi

# Solo usar la variante _FILE si el archivo existe. Render no monta /run/secrets:
# ahí el secreto llega como variable y el helper de secretos la lee directamente.
for cuenta in 01 03; do
  nombre="JWT_SA_${cuenta}_PRIVADA_FILE"
  ruta="${!nombre:-/run/secrets/jwt_sa${cuenta}_privada}"
  if [ -f "$ruta" ]; then
    export "$nombre=$ruta"
  else
    unset "$nombre"
  fi
done

export DISPOSITIVO="${DISPOSITIVO:-sim-01}"
export PYME_ID="${PYME_ID:-1}"
export MAQUINA_ID="${MAQUINA_ID:-7}"
# En Render el intérprete con las dependencias de predicción es el de /venvs/prediccion;
# en local se usa el entorno activo del servicio.
if [ "$destino" = "render" ]; then
  ejecutable=/venvs/prediccion/bin/python
else
  ejecutable=python
fi
exec "$ejecutable" -m ms_prediccion.sembrador "$@"
