#!/bin/bash
# Un Blueprint Sync no debe dejar sin DJANGO_SECRET_KEY al servicio (2026-12-28): se genera, no se pide a mano.
set -u
archivo="${1:-infra/render/render.yaml}"
linea=$(grep -A1 'key: DJANGO_SECRET_KEY' "$archivo" | tail -1)
if [[ "$linea" == *"generateValue: true"* ]]; then echo "OK     DJANGO_SECRET_KEY se genera"; exit 0; fi
echo "FALLA  DJANGO_SECRET_KEY no se genera: ${linea:-sin línea}"; exit 1
