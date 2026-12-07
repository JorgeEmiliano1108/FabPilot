#!/bin/bash
# Construye las imágenes locales (etiqueta fabpilot-<componente>:dev).
set -euo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
for c in "$@"; do
  case "$c" in
    proxy)          ctx="$raiz/infra/proxy" ;;
    nucleo)         ctx="$raiz/nucleo" ;;
    ms-telemetria)  ctx="$raiz/servicios/ms-telemetria" ;;
    ms-prediccion)  ctx="$raiz/servicios/ms-prediccion" ;;
    ms-agentes)     ctx="$raiz/servicios/ms-agentes" ;;
    ms-conocimiento) ctx="$raiz/servicios/ms-conocimiento" ;;
    ms-ingesta)     ctx="$raiz/servicios/ms-ingesta" ;;
    simulador)      ctx="$raiz/simulador" ;;
    *) echo "componente desconocido: $c"; exit 2 ;;
  esac
  podman build -q -t "localhost/fabpilot-$c:dev" "$ctx"
done
