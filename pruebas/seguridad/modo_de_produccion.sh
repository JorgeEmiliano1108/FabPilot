#!/bin/bash
# Las unidades de producción no activan los adaptadores de memoria ni la bandera de desarrollo (DT-29; A02:2025, A10:2025).
# Los servicios solo arrancan con PERSISTENCIA=memoria o ADAPTADORES=memoria si además llevan MODO=desarrollo (PL-10). Esta prueba
# lee los Quadlet y falla si alguno pone cualquiera de las dos cosas: una unidad de producción nunca debe poder arrancar en memoria.
# Las líneas de comentario no cuentan. No necesita Podman. QUADLET_DIR existe solo para probar que la prueba detecta errores.
# Uso: pruebas/seguridad/modo_de_produccion.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"; dir="${QUADLET_DIR:-$raiz/infra/quadlet}"
fallos=0; ok(){ echo "OK     $1"; }; mal(){ echo "FALLA  $1"; fallos=$((fallos + 1)); }
[ -d "$dir" ] || { echo "FALLA  no existe $dir"; exit 1; }
unidades=$(cd "$dir" && ls ./*.container 2>/dev/null | sed 's|^\./||; s|\.container$||')
[ -n "$unidades" ] || { echo "FALLA  no hay unidades .container en $dir"; exit 1; }
for u in $unidades; do
  f="$dir/$u.container"; activo=$(grep -vE '^[[:space:]]*#' "$f")
  malas=$(echo "$activo" | grep -E '^Environment=("?)(MODO=desarrollo|(PERSISTENCIA|ADAPTADORES)=memoria)' | sed 's/^Environment=//' | tr '\n' ' ')
  if [ -n "$malas" ]; then mal "$u: activa $malas"; else ok "$u: sin memoria ni MODO=desarrollo"; fi
  # También por archivo de entorno: una unidad no debe cargar variables de un archivo que esta prueba no puede leer.
  if echo "$activo" | grep -qE '^EnvironmentFile='; then mal "$u: usa EnvironmentFile=; las variables deben estar en la unidad para poder comprobarlas"; fi
done
if [ "$fallos" -eq 0 ]; then echo "modo de producción: todo en orden"; else echo "modo de producción: $fallos fallo(s)"; exit 1; fi
