#!/bin/bash
# La base de las imágenes Python está al día y es la misma en las cinco (PL-19b; DT-71, DT-09; CQ-08, RNF-04; A03:2025).
#  1. Los cinco Containerfile fijan la MISMA base python:3.14-slim por digest (una sola fuente de verdad; evita que una imagen se quede atrás).
#  2. En las imágenes finales construidas, apt y libapt-pkg7.0 tienen al menos la versión que corrige CVE-2026-109518 y zlib1g la que corrige
#     CVE-2026-76844 y CVE-2026-85091 (docs/seguridad/escaneo-2026-11-07.md). Construye las cinco con etiqueta propia (:base, no toca :dev).
# Las versiones mínimas son las de Debian-Security consultadas el 2026-11-08. Uso: pruebas/seguridad/base_de_imagenes.sh [componente...]
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"; etq=base
APT_MIN="3.0.4"; ZLIB_MIN="1:1.3.dfsg+really1.3.1-1+deb13u1"
. "$raiz/infra/versiones.env"                       # DT-77: una sola fuente de digests y versiones
declare -A CTX=( [nucleo]=nucleo [ms-telemetria]=servicios/ms-telemetria [ms-prediccion]=servicios/ms-prediccion [ms-agentes]=servicios/ms-agentes [simulador]=simulador )
fallos=0; source "$raiz/pruebas/lib/comun.sh"

digests=$(for c in "${CTX[@]}"; do grep -h '^FROM docker.io/library/python:3.14-slim@' "$raiz/$c/Containerfile" | sed 's/.*@\(sha256:[0-9a-f]*\).*/\1/'; done | sort | uniq -c)
distintos=$(echo "$digests" | wc -l)
if [ "$distintos" -eq 1 ] && [ -n "$digests" ]; then ok "los Containerfile fijan la misma base: $(echo "$digests" | awk '{print $2}' | cut -c1-19)… ($(echo "$digests" | awk '{print $1}') usos)"
else mal "los Containerfile no fijan una única base:"; echo "$digests" | sed 's/^/         /'; fi

# DT-77: toda copia del digest de PostgreSQL o de la versión de uv debe coincidir con versiones.env.
copias=$(grep -rlF "$POSTGRES_BASE" "$raiz"/infra/quadlet "$raiz"/pruebas 2>/dev/null | wc -l)
uv_copias=$(grep -rlF "uv==$UV_VERSION" "$raiz"/.github/workflows 2>/dev/null | wc -l)
if [ "$copias" -gt 0 ] && [ "$uv_copias" -gt 0 ]; then ok "digests/versiones coinciden con infra/versiones.env ($copias copias de PostgreSQL, $uv_copias de uv)"
else mal "alguna copia de digest/versión difiere de infra/versiones.env"; fi

componentes=("$@"); [ ${#componentes[@]} -gt 0 ] || componentes=(nucleo ms-telemetria ms-prediccion ms-agentes simulador)
for c in "${componentes[@]}"; do
  [ -n "${CTX[$c]:-}" ] || { mal "componente desconocido: $c"; continue; }
  img="localhost/fabpilot-$c:$etq"
  podman build -q -t "$img" "$raiz/${CTX[$c]}" >/dev/null 2>&1 || { mal "$c: no se pudo construir la imagen"; continue; }
  versiones=$(podman run --rm --entrypoint dpkg-query "$img" -W -f '${Package} ${Version}\n' apt libapt-pkg7.0 zlib1g 2>&1)
  for par in "apt:$APT_MIN" "libapt-pkg7.0:$APT_MIN" "zlib1g:$ZLIB_MIN"; do
    pkg=${par%%:*}; min=${par#*:}; v=$(echo "$versiones" | awk -v p="$pkg" '$1==p{print $2}')
    if [ -z "$v" ]; then mal "$c: no se pudo leer la versión de $pkg"
    elif podman run --rm --entrypoint dpkg "$img" --compare-versions "$v" ge "$min"; then ok "$c: $pkg $v (mínimo $min)"
    else mal "$c: $pkg $v es anterior a la versión corregida $min"; fi
  done
done
fin "base de imágenes"
