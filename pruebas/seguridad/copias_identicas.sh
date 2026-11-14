#!/bin/bash
# Las copias del código de seguridad duplicado entre servicios no pueden divergir (S7a; DT-75 a DT-81; A06:2025, A08:2025).
# Cada servicio es una imagen independiente (COPY src), por eso el código se copia en vez de compartirse. Esta prueba compara por hash:
#  1. `adaptadores/entrada/seguridad.py` (verificador de tokens): idéntico en ms-telemetria, ms-prediccion y ms-agentes.
#  2. `tests/claves.py` (claves de prueba): idéntico en los tres servicios.
#  3. `adaptadores/salida/token_servicio.py` (emisor): idéntico en ms-prediccion y ms-agentes salvo la primera línea (docstring con la
#     cuenta), que es la única diferencia permitida.
# Una corrección de seguridad aplicada a una sola copia falla aquí. El verificador del núcleo (Django) es otro código y no se compara.
# RAIZ existe solo para probar que esta prueba detecta errores. Uso: pruebas/seguridad/copias_identicas.sh
set -uo pipefail
raiz="${RAIZ:-$(cd "$(dirname "$0")/../.." && pwd)}"
fallos=0; ok(){ echo "OK     $1"; }; mal(){ echo "FALLA  $1"; fallos=$((fallos + 1)); }

hash_de() { # $1 = ruta; $2 = "normalizar" para ignorar las diferencias permitidas del emisor
  if [ "${2:-}" = normalizar ]; then
    sed '1d' "$1" | sha256sum | cut -d' ' -f1
  else
    sha256sum "$1" | cut -d' ' -f1
  fi
}

comparar() { # $1 = nombre; $2 = modo; resto = rutas relativas a la raíz
  local nombre="$1" modo="$2"; shift 2
  local referencia="" h f distintas=""
  for f in "$@"; do
    if [ ! -f "$raiz/$f" ]; then mal "$nombre: no existe $f"; return; fi
    h=$(hash_de "$raiz/$f" "$modo")
    if [ -z "$referencia" ]; then referencia="$h"; elif [ "$h" != "$referencia" ]; then distintas="$distintas $f"; fi
  done
  if [ -z "$distintas" ]; then ok "$nombre: $# copias idénticas"; else mal "$nombre: difieren de $1:$distintas"; fi
}

comparar "seguridad.py" "" \
  servicios/ms-telemetria/src/ms_telemetria/adaptadores/entrada/seguridad.py \
  servicios/ms-prediccion/src/ms_prediccion/adaptadores/entrada/seguridad.py \
  servicios/ms-agentes/src/ms_agentes/adaptadores/entrada/seguridad.py
comparar "tests/claves.py" "" \
  servicios/ms-telemetria/tests/claves.py servicios/ms-prediccion/tests/claves.py servicios/ms-agentes/tests/claves.py
comparar "token_servicio.py (salvo la primera línea)" normalizar \
  servicios/ms-prediccion/src/ms_prediccion/adaptadores/salida/token_servicio.py \
  servicios/ms-agentes/src/ms_agentes/adaptadores/salida/token_servicio.py

if [ "$fallos" -eq 0 ]; then echo "copias idénticas: todo en orden"; else echo "copias idénticas: $fallos fallo(s)"; exit 1; fi
