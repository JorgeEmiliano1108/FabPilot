#!/bin/bash
# Corre las pruebas de un microservicio (servicios/<nombre>) en su imagen de pruebas.
# Si el servicio usa base (ms-telemetria) levanta un PostgreSQL desechable. Uso: pruebas/ejecutar_servicio.sh ms-telemetria [args pytest]
set -euo pipefail
srv="$1"; shift
raiz="$(cd "$(dirname "$0")/.." && pwd)"
red="fabpilot-prueba-$srv"; bd="pg-prueba-$srv"
limpiar(){ podman rm -f "$bd" >/dev/null 2>&1 || true; podman network rm "$red" >/dev/null 2>&1 || true; }
trap limpiar EXIT; limpiar
podman network create "$red" >/dev/null
dir="$raiz/servicios/$srv"; [ "$srv" = simulador ] && dir="$raiz/simulador"
podman build -q --target pruebas -t "localhost/fabpilot-$srv-pruebas:dev" "$dir" >/dev/null
entorno=(-e CLAVE_SA_01=clave-sa01-solo-pruebas-0123456789 -e CLAVE_SA_02=clave-sa02-solo-pruebas-0123456789 -e CLAVE_SA_03=clave-sa03-solo-pruebas-0123456789)
if [ "$srv" = "ms-telemetria" ]; then
  podman run -d --rm --name "$bd" --network "$red" --tmpfs /var/lib/postgresql -e POSTGRES_PASSWORD=solo-pruebas -e POSTGRES_DB=telemetria \
    docker.io/library/postgres:18-alpine@sha256:10a5c69a83035ab5239f5620d708520e8b28f5aa1f2b20143e6024532edadfb5 >/dev/null
  for _ in $(seq 40); do podman exec "$bd" pg_isready -U postgres -d telemetria -h 127.0.0.1 >/dev/null 2>&1 && break; sleep 1; done; sleep 2
  entorno+=(-e DB_HOST="$bd" -e DB_NAME=telemetria -e DB_USER=postgres -e DB_PASSWORD=solo-pruebas)
fi
podman run --rm --network "$red" "${entorno[@]}" "localhost/fabpilot-$srv-pruebas:dev" pytest "$@"
