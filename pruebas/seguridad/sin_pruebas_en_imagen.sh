#!/bin/bash
# Imágenes de ejecución sin pruebas ni metadatos de construcción (DT-69, S-33; A02:2025, mínimo privilegio): la etapa final no lleva
# `tests/` ni `pyproject.toml`. Construye con etiqueta propia (:sinpruebas, no toca :dev) y mira dentro con `ls`.
# Uso: pruebas/seguridad/sin_pruebas_en_imagen.sh [componente...]   (por defecto, los siete)
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
declare -A CTX=( [nucleo]=nucleo [ms-telemetria]=servicios/ms-telemetria [ms-prediccion]=servicios/ms-prediccion [ms-agentes]=servicios/ms-agentes [ms-conocimiento]=servicios/ms-conocimiento [ms-ingesta]=servicios/ms-ingesta [simulador]=simulador )
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../lib/comun.sh"
componentes=("$@"); [ ${#componentes[@]} -gt 0 ] || componentes=(nucleo ms-telemetria ms-prediccion ms-agentes ms-conocimiento ms-ingesta simulador)
for c in "${componentes[@]}"; do
  [ -n "${CTX[$c]:-}" ] || { mal "componente desconocido: $c"; continue; }
  img="localhost/fabpilot-$c:sinpruebas"
  podman build -q --target final -t "$img" "$raiz/${CTX[$c]}" >/dev/null 2>&1 || { mal "$c: no se pudo construir la imagen"; continue; }
  for ruta in tests pyproject.toml uv.lock; do
    if podman run --rm --entrypoint /usr/bin/test "$img" -e "/app/$ruta" >/dev/null 2>&1; then mal "$c: la imagen final lleva /app/$ruta"
    else ok "$c: la imagen final no lleva /app/$ruta"; fi
  done
done
if [ "$fallos" -eq 0 ]; then echo "sin pruebas en la imagen: todo en orden"; else echo "sin pruebas en la imagen: $fallos fallo(s)"; exit 1; fi
