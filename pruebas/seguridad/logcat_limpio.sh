#!/bin/bash
# Revisa un volcado de `adb logcat` de una corrida de integración (S1 del plan de pruebas por rol).
# Falla si hay excepciones de Flutter o secretos/datos personales en las líneas de la app. Nunca imprime
# el contenido de una línea: solo el número de hallazgos y los números de línea, para no copiar un token
# al log del CI.
# Uso: pruebas/seguridad/logcat_limpio.sh <archivo> | pruebas/seguridad/logcat_limpio.sh --autoprueba
set -uo pipefail

# Líneas que pertenecen a la app o a su pila HTTP; el resto es ruido del sistema.
# El formato de `adb logcat -v time` es «P/Tag(PID): mensaje» (o «P tag : mensaje»).
app_relacionada='[VDIWEF]/([Ff]lutter|dio|okhttp|http)|[VDIWEF][[:space:]]+(flutter|dio|okhttp|http)[[:space:]:]'

fallos=0
ok(){ echo "OK     $1"; }
mal(){ echo "FALLA  $1"; fallos=$((fallos + 1)); }

# Número de líneas que casan el patrón y lista de números de línea, sin el texto.
hallazgos(){ # $1 archivo, $2 patrón, $3 solo líneas de la app (sí/no)
  local archivo="$1" patron="$2" acotar="${3:-no}" lineas n
  if [ "$acotar" = si ]; then
    lineas=$(grep -nEi "$patron" "$archivo" | grep -Ei "$app_relacionada" | cut -d: -f1 | tr '\n' ' ')
  else
    lineas=$(grep -nEi "$patron" "$archivo" | cut -d: -f1 | tr '\n' ' ')
  fi
  n=$(echo "$lineas" | wc -w)
  [ "$n" -gt 0 ] && echo "$n ($lineas)"
  return 0
}

revisar(){
  local archivo="$1" r
  [ -f "$archivo" ] || { echo "FALLA  no existe $archivo" >&2; return 1; }
  # Prioridad E/F del tag flutter en su campo (hora, PID, TID), no cualquier «...e/Flutter» de un texto.
  r=$(hallazgos "$archivo" '[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]+ +[0-9]+ +[0-9]+ [EF][/ ][Ff]lutter|FATAL EXCEPTION|Unhandled Exception')
  [ -z "$r" ] || mal "excepciones de Flutter: $r"
  r=$(hallazgos "$archivo" 'Bearer[[:space:]]+[A-Za-z0-9._~+/=-]{8,}' si)
  [ -z "$r" ] || mal "tokens Bearer: $r"
  r=$(hallazgos "$archivo" 'Authorization:[[:space:]]*[A-Za-z]' si)
  [ -z "$r" ] || mal "cabeceras Authorization: $r"
  r=$(hallazgos "$archivo" 'nvapi-' si)
  [ -z "$r" ] || mal "claves NIM: $r"
  r=$(hallazgos "$archivo" '[Pp]assword[[:space:]]*[:=][[:space:]]*[^[:space:]"]' si)
  [ -z "$r" ] || mal "contraseñas: $r"
  r=$(hallazgos "$archivo" '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}' si)
  [ -z "$r" ] || mal "correos: $r"
  [ "$fallos" -eq 0 ] && ok "logcat limpio: sin excepciones ni secretos en las líneas de la app"
  [ "$fallos" -eq 0 ] || echo "logcat: $fallos tipo(s) de hallazgo"
  [ "$fallos" -eq 0 ]
}

if [ "${1:-}" = "--autoprueba" ]; then
  # Prueba de mutación del propio detector: un volcado limpio pasa y uno con cada patrón falla.
  d=$(mktemp -d); trap 'rm -rf "$d"' EXIT
  printf '%s\n' \
    '12-11 09:00:00.000  1234  1234 I/flutter( 1234): 00:01 +3: registro de un paro' \
    '12-11 09:00:01.000  1234  1234 D/okhttp( 1234): <-- 200 OK https://proxy:8443/api/v1/paros/' \
    '12-11 09:00:02.000   900   900 I ActivityManager: Start proc mx.fabpilot.mantenimiento_predictivo' > "$d/limpio.txt"
  printf '%s\n' \
    '12-11 09:00:00.000  1234  1234 E/flutter( 1234): Exception: falló el envío' \
    '12-11 09:00:01.000  1234  1234 D/dio( 1234): Authorization: Bearer s3cr3t0tok3n' \
    '12-11 09:00:02.000  1234  1234 I/flutter( 1234): usuario ana@fab.mx' \
    '12-11 09:00:03.000  1234  1234 I/flutter( 1234): NIM=nvapi-abc123' \
    '12-11 09:00:04.000  1234  1234 I/flutter( 1234): password=s3cr3t0pass' > "$d/sucio.txt"
  if "$0" "$d/limpio.txt" >/dev/null; then ok "un logcat limpio pasa"; else mal "un logcat limpio no pasa"; fi
  if "$0" "$d/sucio.txt" >"$d/salida"; then mal "un logcat con secretos pasa"; else ok "un logcat con secretos falla"; fi
  if grep -qE 's3cr3t0tok3n|ana@fab\.mx|nvapi-abc123|s3cr3t0pass' "$d/salida"; then
    mal "la salida repite un secreto del log"
  else ok "la salida no repite ningún secreto";
  fi
  [ "$fallos" -eq 0 ] && { echo "autoprueba: todo en orden"; exit 0; }
  echo "autoprueba: $fallos fallo(s)"; exit 1
fi

[ $# -eq 1 ] || { echo "Uso: $0 <archivo> | $0 --autoprueba" >&2; exit 2; }
revisar "$1"
