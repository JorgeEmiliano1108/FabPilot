#!/bin/bash
# Pruebas de arquitectura de los microservicios (RNF-02, P-U06): contratos de import-linter sobre el
# código real y prueba negativa. Corre en la imagen de pruebas (PYTHONPATH=/app/src), como ejecutar_servicio.sh.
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
  "$raiz/pruebas/arquitectura/p_u06_importacion_prohibida.sh" "$srv"
done
