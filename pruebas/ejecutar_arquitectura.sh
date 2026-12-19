#!/bin/bash
# Pruebas de arquitectura de los microservicios (RNF-02): contratos de import-linter sobre el
# código real (la prueba negativa de P-U06 vive en tests/unidad/test_arquitectura.py de cada servicio). Corre en la imagen de pruebas (PYTHONPATH=/app/src), como ejecutar_servicio.sh.
# Uso: pruebas/ejecutar_arquitectura.sh [ms-telemetria ms-prediccion ms-agentes]   (sin argumentos, los tres)
set -euo pipefail
raiz="$(cd "$(dirname "$0")/.." && pwd)"
echo "== nucleo (import-linter)"
podman build -q --target pruebas -t localhost/fabpilot-nucleo-pruebas:dev "$raiz/nucleo" >/dev/null
podman run --rm localhost/fabpilot-nucleo-pruebas:dev lint-imports
servicios=("$@"); [ ${#servicios[@]} -gt 0 ] || servicios=(ms-telemetria ms-prediccion ms-agentes)
for srv in "${servicios[@]}"; do
  echo "== $srv"
  podman build -q --target pruebas -t "localhost/fabpilot-$srv-pruebas:dev" "$raiz/servicios/$srv" >/dev/null
  podman run --rm "localhost/fabpilot-$srv-pruebas:dev" lint-imports
done
