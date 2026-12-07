#!/bin/bash
# Rotación de la clave NIM (WP-07 / DT-83; ADR 0028).
# La clave entra SOLO por stdin. Nunca por argumentos, variables exportadas ni archivos.
#Requiere confirmación explícita y deja la rotación lista para verificar con NIM real.
set -euo pipefail

raiz=$(cd "$(dirname "$0")/../.." && pwd)
confirmar=0
for arg in "$@"; do
  case "$arg" in
    --si) confirmar=1 ;;
    *) echo "ERROR: este script no acepta argumentos con la clave. Pásala por stdin." >&2; exit 2 ;;
  esac
done
if [ "$confirmar" -ne 1 ]; then
  echo "Uso: printf '%s' 'NUEVA_CLAVE' | $0 --si" >&2
  exit 2
fi
command -v podman >/dev/null 2>&1 || { echo "FALLA: hace falta podman" >&2; exit 1; }
if [ -t 0 ]; then
  echo "FALLA: la clave debe llegar por stdin (pipe), no por terminal." >&2
  exit 2
fi

IFS= read -r clave || true
clave="${clave%$'\r'}"
if [ -z "$clave" ]; then
  echo "FALLA: stdin está vacío; no se rotó nada." >&2
  exit 1
fi
case "$clave" in
  nvapi-*) ;;
  *) echo "FALLA: la clave no tiene el prefijo esperado; no se rotó nada." >&2; exit 1 ;;
esac

# --replace conserva el nombre del secreto, así que los Quadlet no cambian.
printf '%s' "$clave" | podman secret create --replace nim_api_key - >/dev/null
unset clave

if command -v systemctl >/dev/null 2>&1 && systemctl --user cat ms-agentes.container >/dev/null 2>&1; then
  systemctl --user restart ms-agentes.container
else
  podman restart ms-agentes
fi

# Comprobación sin imprimir la clave: el secreto sigue montado y el servicio arranca.
podman exec ms-agentes sh -c 'test -s /run/secrets/nim_api_key' \
  || { echo "FALLA: C-04 no ve el secreto rotado" >&2; exit 1; }
podman exec ms-agentes python - <<'PY' || { echo "FALLA: C-04 no respondió tras la rotación" >&2; exit 1; }
import json, urllib.request
estado = json.load(urllib.request.urlopen('http://127.0.0.1:8000/v1/salud', timeout=5))
assert estado['estado'] == 'ok', estado
PY

echo "OK: secreto nim_api_key rotado y C-04 reiniciado."
echo "Siguiente: revocar la clave antigua en NVIDIA y ejecutar la evaluación con NIM real."
