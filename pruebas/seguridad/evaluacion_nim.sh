#!/bin/bash
# DT-70: la evaluación con NIM real está preparada pero NO se afirma que se ejecutó sin clave.
set -uo pipefail
raiz=$(cd "$(dirname "$0")/../.." && pwd)
fallo=0
f(){ echo "FALLA: $*" >&2; fallo=1; }; ok(){ echo "OK     $*"; }
runner="$raiz/infra/scripts/evaluar-nim.sh"
prueba="$raiz/servicios/ms-agentes/tests/contrato/test_evaluacion_inyeccion.py"
evidencia="$raiz/docs/seguridad/evaluacion-nim-2026-12.md"

[ -x "$runner" ] || f "falta evaluar-nim.sh ejecutable"
grep -q -- '--secret nim_api_key' "$runner" || f "el runner no monta el secreto"
grep -q 'NIM_API_KEY_FILE=/run/secrets/nim_api_key' "$runner" || f "el runner no entrega la clave por archivo"
if grep -q 'NIM_API_KEY=' "$runner"; then f "el runner expone NIM_API_KEY"; else ok "clave solo por archivo"; fi
grep -q '_clave_nim' "$prueba" || f "la prueba no lee NIM_API_KEY_FILE"
grep -q 'test_inyeccion_con_nim_real' "$prueba" || f "falta el caso opt-in con NIM real"
[ -f "$evidencia" ] || f "falta el registro de evidencia"
grep -qi 'pendiente' "$evidencia" && ok "el registro declara honestamente que la corrida está pendiente" || f "el registro afirma un resultado no ejecutado"
[ "$fallo" -eq 0 ] && echo "OK: evaluación con NIM real preparada (sin ejecutar)"
exit "$fallo"
