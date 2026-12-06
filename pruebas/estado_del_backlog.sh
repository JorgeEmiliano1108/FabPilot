#!/bin/bash
# Fase 0 (WP-02): un issue `closed` necesita evidencia y la deuda no puede dar por
# hecha una brecha que el código contradice. Hoy falla con los issues 09-13 y con
# DT-19 / DT-23, marcados «Hecha» sin persistencia ni disparo en el árbol actual.
# No toca tu pila. Uso: pruebas/estado_del_backlog.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/.." && pwd)"
fallos=0
ok(){ echo "OK     $1"; }
mal(){ echo "FALLA  $1"; fallos=$((fallos + 1)); }

registro="$raiz/docs/evidencia/fase0-backlog.md"
[ -f "$registro" ] || { echo "FALLA  falta $registro"; exit 1; }

for n in 09-simulador-y-red-borde 10-tokens-aud-iat-y-signing-key 11-paginacion-tls-y-secretos 12-ingesta-y-enmascarado 13-security-md-e-incidentes; do
  f="$raiz/.scratch/backend-v0.2/issues/$n.md"
  # .scratch/ está ignorado por git: en CI se valida contra el registro versionado.
  if [ -f "$f" ]; then
    if grep -q '^Status: closed' "$f"; then mal "$n sigue closed sin evidencia de cierre"; else ok "$n no está cerrado en falso"; fi
  elif grep -q "| ${n%%-*} · .*needs-triage" "$registro"; then
    ok "$n figura como needs-triage en el registro versionado"
  else
    mal "$n no está en el tracker ni en el registro versionado"
  fi
done

deuda="$raiz/docs/deuda-tecnica.md"
# Una deuda puede declararse hecha solo si su fila nombra la evidencia que la cierra.
declare -A EVIDENCIA=( [DT-19]=AlmacenPostgres [DT-23]=RegistroDePredicciones )
for dt in DT-19 DT-23; do
  fila=$(grep -F "| $dt |" "$deuda" || true)
  estado=$(echo "$fila" | awk -F'|' '{print $NF}')
  if [ -z "$fila" ]; then
    mal "falta la fila de $dt"
  elif echo "$estado" | grep -q 'Hecha'; then
    if echo "$fila" | grep -q "${EVIDENCIA[$dt]}"; then ok "$dt cerrada con evidencia"; else mal "$dt se declara hecha sin ${EVIDENCIA[$dt]}"; fi
  else
    ok "$dt no se declara hecha"
  fi
done
regla=$(grep 'Cerrados hasta hoy' "$deuda" || true)
if echo "$regla" | grep -q 'DT-19' && echo "$regla" | grep -q 'DT-23'; then
  ok "la regla de cierre lista DT-19 y DT-23 con evidencia"
else
  mal "la regla de cierre no lista DT-19 y DT-23"
fi

if [ "$fallos" -eq 0 ]; then echo "estado del backlog: todo en orden"; else echo "estado del backlog: $fallos fallo(s)"; exit 1; fi
