#!/bin/bash
# Corre las pruebas de un microservicio (servicios/<nombre>) en su imagen de pruebas.
# Si el servicio usa base (ms-telemetria o ms-prediccion) levanta un PostgreSQL desechable.
# Uso: pruebas/ejecutar_servicio.sh ms-telemetria [args pytest]
set -euo pipefail
srv="$1"; shift
raiz="$(cd "$(dirname "$0")/.." && pwd)"
red="fabpilot-prueba-$srv"; bd="pg-prueba-$srv"
limpiar(){ podman rm -f "$bd" >/dev/null 2>&1 || true; podman network rm "$red" >/dev/null 2>&1 || true; }
trap limpiar EXIT; limpiar
podman network create "$red" >/dev/null
dir="$raiz/servicios/$srv"; [ "$srv" = simulador ] && dir="$raiz/simulador"
podman build -q --target pruebas -t "localhost/fabpilot-$srv-pruebas:dev" "$dir" >/dev/null
entorno=()   # los servicios ya no leen las claves HMAC antiguas (ADR 0006 v2): las pruebas generan sus pares Ed25519 en memoria
case "$srv" in
  ms-telemetria|ms-prediccion)
    [ "$srv" = "ms-telemetria" ] && basedatos=telemetria || basedatos=riesgo
    podman run -d --rm --name "$bd" --network "$red" --tmpfs /var/lib/postgresql -e POSTGRES_PASSWORD=solo-pruebas -e POSTGRES_DB="$basedatos" \
      docker.io/library/postgres:18-alpine@sha256:10a5c69a83035ab5239f5620d708520e8b28f5aa1f2b20143e6024532edadfb5 >/dev/null
    for _ in $(seq 40); do podman exec "$bd" pg_isready -U postgres -d "$basedatos" -h 127.0.0.1 >/dev/null 2>&1 && break; sleep 1; done; sleep 2
    entorno+=(-e DB_HOST="$bd" -e DB_NAME="$basedatos" -e DB_USER=postgres -e DB_PASSWORD=solo-pruebas)
    ;;
esac
# DT-03: la corrida completa (sin rutas ni -k, solo opciones) mide la cobertura contra el umbral de pyproject; una corrida parcial no.
cobertura=(--cov --cov-report=term); [ "$srv" = simulador ] && cobertura=()  # el simulador no mide cobertura
for a in "$@"; do case "$a" in -q|-v|-x|-p|no:randomly) ;; *) cobertura=();; esac; done
# DT-30: los falsos de contrato se verifican contra los OpenAPI publicados; solo lectura y sin red.
podman run --rm --network "$red" -v "$raiz/docs/contratos:/contratos:ro" -e CONTRATOS_DIR=/contratos --security-opt label=disable "${entorno[@]}" "localhost/fabpilot-$srv-pruebas:dev" pytest "${cobertura[@]}" "$@"
