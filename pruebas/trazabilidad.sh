#!/bin/bash
# Ingeniería de requisitos: todo RF/RNF de §3 debe tener fila en §4.1 y una prueba en §4.2.
# Los huérfanos declarados (RF-16, RF-17, RF-24) deben decirlo explícitamente en §4.1.
# RF-13 ya no es huérfano: se implementó en la Ola 4 y nombra sus pruebas en §4.1.
set -uo pipefail
raiz="$(cd "$(dirname "$0")/.." && pwd)"
matriz="${MATRIZ:-$raiz/docs/MATRIZ_TRAZABILIDAD.md}"
catalogo="${CATALOGO:-$raiz/docs/MATRIZ_TRAZABILIDAD.md}"
fallos=0
ids=$(awk '/^### 3\.1/,/^### 3\.3/' "$matriz" | grep -oE '^\| (RF|RNF)-[0-9]+' | sed 's/^| //' | sort -u)
s41=$(awk '/^### 4\.1/,/^### 4\.2/' "$matriz" | sed 's/\*\*//g')
# Las propuestas llevan `**` en el catálogo: se quita antes de buscar los IDs.
s42=$(awk '/^### 4\.2/,/^### 4\.3/' "$catalogo" | sed 's/\*\*//g')
catalogo_de_pruebas=$(grep -oE '\| P-[A-Z][0-9]+' <<< "$s42" | tr -d '| ' | sort -u)
[ -n "$ids" ] || { echo "FALLA  no se encontraron requisitos en §3"; exit 1; }
for id in $ids; do
  fila=$(grep -F "| $id" <<< "$s41" | head -1)
  if [ -z "$fila" ]; then
    echo "FALLA  $id no tiene fila en §4.1"; fallos=$((fallos + 1)); continue
  fi
  case "$fila" in
    *huérfano*|*'fuera del MVP'*) echo "OK     $id: huérfano declarado en §4.1"; continue ;;
  esac
  pruebas=$(grep -oE 'P-[A-Z][0-9]+' <<< "$fila" | sort -u)
  if [ -z "$pruebas" ]; then
    echo "FALLA  $id no nombra ninguna prueba en §4.1"; fallos=$((fallos + 1)); continue
  fi
  for p in $pruebas; do
    if grep -qFx "$p" <<< "$catalogo_de_pruebas"; then :; else
      echo "FALLA  $p de $id no está en el catálogo §4.2"; fallos=$((fallos + 1))
    fi
  done
done
# DT-14: cada P-* del catálogo tiene un archivo de prueba que la nombra o declara por qué no (recortada o sin ejecutar).
for p in $catalogo_de_pruebas; do
  fila=$(grep -E "^\| \**$p\b" <<< "$s42" | head -1)
  case "$fila" in *recortada*|*'sin ejecutar'*) continue ;; esac
  if ! grep -rqE "\b$p\b" "$raiz"/nucleo/tests "$raiz"/servicios/*/tests "$raiz"/libs/*/tests "$raiz"/app/test "$raiz"/app/integration_test "$raiz"/pruebas "$raiz"/simulador/tests 2>/dev/null; then
    echo "FALLA  $p no tiene prueba que la nombre ni está declarada recortada o sin ejecutar"; fallos=$((fallos + 1))
  fi
done
if [ "$fallos" -eq 0 ]; then echo "trazabilidad: todo en orden ($(echo "$ids" | wc -l) requisitos)"; else echo "trazabilidad: $fallos fallo(s)"; exit 1; fi
