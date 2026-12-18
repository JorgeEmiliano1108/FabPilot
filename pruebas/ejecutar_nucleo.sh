#!/bin/bash
# Corre las pruebas de C-03 contra un PostgreSQL desechable (no toca C-07). Uso: pruebas/ejecutar_nucleo.sh [args de pytest]
set -euo pipefail
raiz="$(cd "$(dirname "$0")/.." && pwd)"
red=fabpilot-prueba-nucleo; bd=pg-prueba-nucleo
limpiar(){ podman rm -f "$bd" >/dev/null 2>&1 || true; podman network rm "$red" >/dev/null 2>&1 || true; }
trap limpiar EXIT; limpiar
podman network create "$red" >/dev/null
podman run -d --rm --name "$bd" --network "$red" --tmpfs /var/lib/postgresql \
  -e POSTGRES_PASSWORD=solo-pruebas docker.io/library/postgres:18-alpine@sha256:10a5c69a83035ab5239f5620d708520e8b28f5aa1f2b20143e6024532edadfb5 >/dev/null
podman build -q --target pruebas -t localhost/fabpilot-nucleo-pruebas:dev "$raiz/nucleo" >/dev/null
for _ in $(seq 40); do podman exec "$bd" pg_isready -U postgres -h 127.0.0.1 >/dev/null 2>&1 && break; sleep 1; done
sleep 2
# DT-03: la corrida completa (sin rutas ni -k, solo opciones) mide la cobertura contra el umbral de pyproject; una corrida parcial no.
cobertura=(--cov --cov-report=term)
for a in "$@"; do case "$a" in -q|-v|-x|-p|no:randomly) ;; *) cobertura=();; esac; done
podman run --rm --network "$red" \
  -e DJANGO_SECRET_KEY=clave-de-pruebas-de-al-menos-32-bytes -e DB_HOST="$bd" -e DB_NAME=nucleo -e DB_USER=postgres -e DB_PASSWORD=solo-pruebas \
  localhost/fabpilot-nucleo-pruebas:dev pytest "${cobertura[@]}" "$@"
