#!/bin/bash
# Vulnerabilidades y secretos en las imágenes propias (P-S11, P-S13; A03:2025, A08:2025; DT-119). Lo usan ci.yml, el escaneo
# programado y ci-local.sh: un solo sitio. Escanea TODAS y falla al final, porque abortar en la primera ocultaría las demás.
# Las imágenes deben estar construidas (infra/scripts/construir.sh). RUNTIME fuerza podman o docker para ejecutar Trivy.
# Uso: pruebas/seguridad/trivy_imagenes.sh [componente...]
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"; TRIVY=0.76.1
runtime="${RUNTIME:-$(command -v podman >/dev/null 2>&1 && echo podman || echo docker)}"
componentes=("$@"); [ ${#componentes[@]} -gt 0 ] || mapfile -t componentes < <("$raiz/infra/scripts/construir.sh" --lista)
tmp=$(mktemp -d); trap 'rm -rf -- "$tmp"' EXIT
mkdir -p "$tmp/cache"   # la base de vulnerabilidades se descarga una vez para todas las imágenes
opciones=(--rm -v "$tmp:/w" -v "$tmp/cache:/root/.cache")
[ "$runtime" = podman ] && opciones+=(--security-opt label=disable)

rc=0
for c in "${componentes[@]}"; do
  podman save "localhost/fabpilot-$c:dev" -o "$tmp/imagen.tar" 2>/dev/null || { echo "FALLA  $c: no está construida"; rc=1; continue; }
  "$runtime" run "${opciones[@]}" "docker.io/aquasec/trivy:$TRIVY" image --input /w/imagen.tar --quiet --format json \
    --list-all-pkgs --severity CRITICAL,HIGH --ignore-unfixed --output "/w/$c.json" || { echo "FALLA  $c: Trivy no terminó"; rc=1; }
  python3 "$raiz/pruebas/seguridad/evaluar_trivy.py" "$c" "$tmp/$c.json" || rc=1
  rm -f -- "$tmp/imagen.tar"
done
if [ "$rc" -eq 0 ]; then echo "trivy sobre las imágenes: todo en orden"; else echo "trivy sobre las imágenes: fallo"; fi
exit "$rc"
