#!/bin/bash
# Evaluación LLM01 con NIM real (DT-70 / WP-14). Lee la clave desde el Podman secret,
# nunca desde una variable ni desde un archivo del repositorio. Sin segundo argumento, corre el caso opt-in.
set -euo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
podman secret exists nim_api_key >/dev/null 2>&1 || { echo "FALTA: Podman secret nim_api_key" >&2; exit 1; }

podman build -q --target pruebas -t localhost/fabpilot-ms-agentes-pruebas:dev "$raiz/servicios/ms-agentes" >/dev/null
podman run --rm \
  --secret nim_api_key,target=/run/secrets/nim_api_key \
  -e NIM_API_KEY_FILE=/run/secrets/nim_api_key \
  -e URL_NIM="${URL_NIM:-https://integrate.api.nvidia.com/v1}" \
  localhost/fabpilot-ms-agentes-pruebas:dev \
  pytest -q tests/contrato/test_evaluacion_inyeccion.py::test_inyeccion_con_nim_real "$@"
