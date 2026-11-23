#!/bin/bash
# DT-69 / PL-18: la etapa FINAL de cada imagen copia solo código/dependencias, nunca tests/ ni pyproject de desarrollo.
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"; fallos=0; source "$raiz/pruebas/lib/comun.sh"
for c in nucleo ms-telemetria ms-prediccion ms-agentes simulador; do
  case "$c" in nucleo) f="$raiz/nucleo/Containerfile";; simulador) f="$raiz/simulador/Containerfile";; *) f="$raiz/servicios/$c/Containerfile";; esac
  final=$(awk '/^FROM .* AS final/{f=1} f' "$f")
  if echo "$final" | grep -q 'COPY \. \.'; then
    mal "$c: etapa final con COPY . . (arrastra tests/)"
  else ok "$c: etapa final sin COPY . ."; fi
done
fin "imágenes sin tests"
