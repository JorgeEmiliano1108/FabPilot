#!/bin/bash
# Mutación automatizada (C-6): cada mutación de la lista DEBE romper su test. Prueba la CALIDAD de las pruebas,
# no el código: si un cambio deliberado no falla, esa garantía no está realmente cubierta.
# La lista es datos versionados; los archivos se restauran siempre (trap). Sin dependencias nuevas: Python stdlib.
set -uo pipefail
raiz="$(cd "$(dirname "$0")/.." && pwd)"; lista="$raiz/pruebas/mutaciones/lista.txt"
fallos=0; aplicadas=0
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"; for f in "$tmp"/*.bak; do [ -e "$f" ] && cp "$f" "${f%.bak}"; done' EXIT

mutar(){ python3 - "$1" "$2" "$3" <<'PY'
import sys
ruta, viejo, nuevo = sys.argv[1:4]
p = open(ruta).read()
if viejo not in p:
    print(f"NO ENCONTRADO: {viejo[:60]}"); sys.exit(2)
open(ruta, "w").write(p.replace(viejo, nuevo, 1))
PY
}

correr(){
  # Quinto campo de la lista: «servicio» ejecuta las pruebas de ms-agentes; el resto, las de C-03.
  if [ "${runner:-}" = "servicio" ]; then pruebas/ejecutar_servicio.sh ms-agentes "$@"
  else pruebas/ejecutar_nucleo.sh "$@"; fi
}

while IFS='|' read -r archivo original reemplazo test runner; do
  case "$archivo" in ''|'#'*) continue;; esac
  [ -f "$raiz/$archivo" ] || { echo "FALLA  no existe $archivo"; fallos=$((fallos+1)); continue; }
  # Baseline: el test debe PASAR sin mutar; si no, no se puede medir la mutación.
  correr "$test" -q >"$tmp/base" 2>&1 || { echo "FALLA  el test $test no pasa sin mutar (baseline roto)"; fallos=$((fallos+1)); continue; }
  cp "$raiz/$archivo" "$tmp/$(echo "$archivo" | tr '/' '_').bak"
  mutar "$raiz/$archivo" "$original" "$reemplazo" || { fallos=$((fallos+1)); continue; }
  aplicadas=$((aplicadas+1))
  if correr "$test" -q >"$tmp/salida" 2>&1; then
    echo "FALLA  la mutación no rompió $test ($archivo)"; fallos=$((fallos+1))
  else
    echo "OK     mutación detectada: $archivo -> $test"
  fi
  cp "$tmp/$(echo "$archivo" | tr '/' '_').bak" "$raiz/$archivo"
done < "$lista"

echo "mutaciones: $aplicadas aplicadas, $fallos fallo(s)"
[ "$fallos" -eq 0 ] || exit 1
