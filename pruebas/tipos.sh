#!/bin/bash
# mypy estricto en el dominio de los cinco servicios y en los módulos del núcleo sin Django (DT-03, T-24). Cada uno declara su alcance en `[tool.mypy]` de su pyproject y
# usa el mypy fijado en su uv.lock (`uv run --frozen`: no toca el lock). Ampliar el alcance es una decisión por PR; relajarlo, no.
# Uso: pruebas/tipos.sh [servicio...]
set -uo pipefail
raiz="$(cd "$(dirname "$0")/.." && pwd)"
command -v uv >/dev/null || { echo "FALLA  hace falta uv"; exit 1; }
source "$raiz/pruebas/lib/comun.sh"
servicios=("$@"); [ ${#servicios[@]} -gt 0 ] || servicios=(nucleo ms-telemetria ms-prediccion ms-agentes ms-conocimiento ms-ingesta)
for s in "${servicios[@]}"; do
  dir="$raiz/servicios/$s"; [ "$s" = nucleo ] && dir="$raiz/nucleo"; [ -d "$dir" ] || dir="$s"
  if salida=$(cd "$dir" && uv run -q --frozen mypy 2>&1); then ok "$s: $(tail -1 <<<"$salida")"
  else mal "$s: $(tail -3 <<<"$salida" | tr '\n' ' ')"; fi
done
if [ "$fallos" -eq 0 ]; then echo "tipos: todo en orden"; else echo "tipos: $fallos fallo(s)"; exit 1; fi
