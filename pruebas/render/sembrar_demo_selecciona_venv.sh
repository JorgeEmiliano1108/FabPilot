#!/bin/bash
# ADR 0040: el sembrador de demo debe arrancar dentro de la imagen Render aunque
# el llamador no exporte FABPILOT_DESTINO. Señal observable: `sembrador --help`
# importa los modelos (pydantic); con el intérprete de núcleo falla.
# Uso: pruebas/render/sembrar_demo_selecciona_venv.sh   (IMAGEN=... para otra etiqueta)
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
img="${IMAGEN:-localhost/fabpilot-render:dev}"
script="$raiz/infra/scripts/sembrar-demo.sh"

salida=$(podman run --rm --security-opt label=disable \
  -e FABPILOT_DESTINO= \
  -v "$script:/app/sembrar-demo.sh:ro" \
  --entrypoint /bin/bash "$img" -c '/app/sembrar-demo.sh --help' 2>&1)
estado=$?

if [ "$estado" -eq 0 ] && printf '%s' "$salida" | grep -q 'usage: ms_prediccion.sembrador'; then
  echo "OK     sembrador arranca sin FABPILOT_DESTINO (interprete de prediccion)"
else
  echo "FALLA  sembrador sin FABPILOT_DESTINO (estado=$estado):"
  printf '%s\n' "$salida" | head -8
  exit 1
fi
