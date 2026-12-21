#!/bin/bash
# Construye las imágenes locales (etiqueta fabpilot-<componente>:dev). Sin argumentos construye todas; `--lista` las nombra.
set -euo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
TODOS=(proxy nucleo ms-telemetria ms-prediccion ms-agentes ms-conocimiento ms-ingesta simulador)
if [ "${1:-}" = --lista ]; then printf '%s\n' "${TODOS[@]}"; exit 0; fi
# `--sin-cache`: vuelve a ejecutar las capas de parches (`apk upgrade`); con caché, podman repite la del primer día.
cache=()
if [ "${1:-}" = --sin-cache ]; then cache=(--no-cache); shift; fi
[ $# -gt 0 ] || set -- "${TODOS[@]}"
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
  podman build -q "${cache[@]}" -t "localhost/fabpilot-$c:dev" "$ctx"
done
