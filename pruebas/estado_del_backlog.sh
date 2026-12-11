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

# DEUDA_MD existe solo para la autoprueba: apunta el script a una copia alterada de la tabla.
deuda="${DEUDA_MD:-$raiz/docs/deuda-tecnica.md}"
# Verdad de la deuda de pruebas (corte 0 del plan de pruebas): una fila viva no puede describir
# un hueco que el código ya cerró. Si la foto está vieja, el plan mide lo que ya está hecho.
fila34=$(grep -F "| DT-34 |" "$deuda" || true)
if echo "$fila34" | grep -q '0 usos de `meetsGuideline`' && grep -rq 'meetsGuideline' "$raiz/app/test"; then
  mal "DT-34 dice «0 usos de meetsGuideline» pero app/test ya los tiene"
else
  ok "DT-34 no niega los usos de meetsGuideline que existen"
fi

fila20=$(grep -F "| DT-20 |" "$deuda" || true)
fila35=$(grep -F "| DT-35 |" "$deuda" || true)
if { echo "$fila20"; echo "$fila35"; } | grep -q 'sin `integration_test`\|sin integration_test' \
   && compgen -G "$raiz/app/integration_test/*_test.dart" >/dev/null; then
  mal "la deuda dice «sin integration_test» pero app/integration_test tiene pruebas"
else
  ok "la deuda no niega las pruebas de integración que existen"
fi

# Una deuda puede declararse hecha solo si su fila nombra la evidencia que la cierra.
# DT-84 se cierra con la URL de una corrida de la matriz en la que las cuatro APIs quedaron en verde.
declare -A EVIDENCIA=( [DT-19]=AlmacenPostgres [DT-23]=RegistroDePredicciones [DT-84]='/actions/runs/[0-9]+' )
for dt in DT-19 DT-23 DT-84; do
  fila=$(grep -F "| $dt |" "$deuda" || true)
  estado=$(echo "$fila" | awk -F'|' '{print $NF}')
  if [ -z "$fila" ]; then
    mal "falta la fila de $dt"
  elif echo "$estado" | grep -q 'Hecha'; then
    if echo "$fila" | grep -qE "${EVIDENCIA[$dt]}"; then ok "$dt cerrada con evidencia"; else mal "$dt se declara hecha sin ${EVIDENCIA[$dt]}"; fi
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

# Autoprueba: declarar DT-84 hecha sin la URL de la corrida de la matriz debe detectarse.
if [ -z "${DEUDA_MD:-}" ]; then
  falso=$(mktemp)
  awk -F'|' 'BEGIN{OFS="|"} /^\| DT-84 \|/{$NF=" Hecha "} {print}' "$deuda" > "$falso"
  if DEUDA_MD="$falso" "$0" >/dev/null 2>&1; then mal "no detecta DT-84 hecha sin URL"; else ok "detecta DT-84 hecha sin URL"; fi
  awk -F'|' 'BEGIN{OFS="|"} /^\| DT-84 \|/{$NF=" Hecha (2026-12-10: corrida https://github.com/JorgeEmiliano1108/FabPilot/actions/runs/1, 4/4 APIs) "} {print}' "$deuda" > "$falso"
  if DEUDA_MD="$falso" "$0" >/dev/null 2>&1; then ok "acepta DT-84 hecha con la URL"; else mal "rechaza DT-84 hecha con la URL"; fi
  # La foto vieja también se detecta: «0 usos» y «sin integration_test» son falsos en el árbol actual.
  awk -F'|' 'BEGIN{OFS="|"} /^\| DT-34 \|/{$3=" **Accesibilidad:** 0 usos de `meetsGuideline` en `app/test/` "; print; next} {print}' "$deuda" > "$falso"
  if DEUDA_MD="$falso" "$0" >/dev/null 2>&1; then mal "no detecta DT-34 con «0 usos» falso"; else ok "detecta DT-34 con «0 usos» falso"; fi
  awk -F'|' 'BEGIN{OFS="|"} /^\| DT-20 \|/{$3=" Pantallas sin `integration_test` "} {print}' "$deuda" > "$falso"
  if DEUDA_MD="$falso" "$0" >/dev/null 2>&1; then mal "no detecta «sin integration_test» falso"; else ok "detecta «sin integration_test» falso"; fi
  rm -f "$falso"
fi

if [ "$fallos" -eq 0 ]; then echo "estado del backlog: todo en orden"; else echo "estado del backlog: $fallos fallo(s)"; exit 1; fi
