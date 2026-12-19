#!/bin/bash
# DT-77 (A03:2025): cada digest de imagen base y la versión de uv que se repiten por el repositorio salen de
# infra/versiones.env. Sin red ni contenedores: busca los literales y falla si alguno difiere de la fuente.
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
source "$raiz/pruebas/lib/comun.sh"
source "$raiz/infra/versiones.env"
cd "$raiz" || exit 2

# Archivos versionados que pueden llevar el literal (no las lecturas de docs ni los locks).
archivos=$(git ls-files -- '*Containerfile' '*.container' '*.sh' '*.yml' | grep -v '^pruebas/seguridad/versiones_unicas.sh$')

comprobar() {  # nombre  patrón-de-la-imagen-sin-digest  valor-canónico
  local nombre="$1" patron="$2" canonico="$3" malos
  malos=$(grep -nE "${patron}@sha256:[0-9a-f]{64}" $archivos 2>/dev/null | grep -vF "$canonico")
  if [ -z "$malos" ]; then ok "$nombre: todos los literales coinciden con infra/versiones.env"
  else mal "$nombre: hay literales distintos de infra/versiones.env"; echo "$malos" | cut -c1-150 | sed 's/^/         /'; fi
}
comprobar "python:3.14-slim" "docker.io/library/python:3.14-slim" "$PYTHON_SLIM"
comprobar "postgres:18-alpine" "docker.io/library/postgres:18-alpine" "$POSTGRES_ALPINE"
comprobar "pgvector" "docker.io/pgvector/pgvector:pg18" "$PGVECTOR"

versiones_uv=$(grep -hoE 'uv==[0-9.]+' $archivos | sort -u)
if [ "$versiones_uv" = "uv==$UV_VERSION" ]; then ok "uv: una sola versión ($UV_VERSION)"
else mal "uv: versiones distintas de $UV_VERSION:"; echo "$versiones_uv" | sed 's/^/         /'; fi

if [ "$fallos" -eq 0 ]; then echo "versiones únicas: todo en orden"; else echo "versiones únicas: $fallos fallo(s)"; exit 1; fi
