#!/bin/bash
# El CI de GitHub equivale a pruebas/ci-local.sh (AU-1; DT-55; A03:2025, A08:2025). Lo que se verifica en local debe verificarse también
# en el CI, o un cambio podría pasar aquí y romperse allí sin que nadie lo vea. La prueba lee los dos archivos (no ejecuta nada):
#  1. Todo script del repositorio (.sh o .py de pruebas o de infra) que ci-local.sh ejecuta como etapa aparece en ci.yml.
#  2. Todo `actions/checkout` lleva `persist-credentials: false` (contenedores de terceros montan el espacio de trabajo).
#  3. El bucle de Trivy acumula el código de salida y falla al final: abortar en la primera imagen ocultaría los hallazgos de las demás.
#  4. Ningún resto de las claves HMAC antiguas (CLAVE_SA_0X) en ci.yml ni en los ejecutores de pruebas.
#  5. Todo script del repositorio que ci.yml o ci-local.sh citan como comando existe: un paso que llama a un archivo borrado se ve
#     verde en esta paridad y rojo solo al ejecutarse (pasó en S2 con `copias_identicas.sh`).
# CI_YML y CI_LOCAL existen solo para probar que esta prueba detecta errores. Uso: pruebas/seguridad/paridad_ci.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
ci="${CI_YML:-$raiz/.github/workflows/ci.yml}"; local_sh="${CI_LOCAL:-$raiz/pruebas/ci-local.sh}"
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../lib/comun.sh"
[ -f "$ci" ] && [ -f "$local_sh" ] || { echo "FALLA  no se encuentran $ci o $local_sh"; exit 1; }

# 1. Etapas de ci-local.sh que son scripts del repositorio (de pruebas o de infra).
scripts=$(sed -n 's/^[[:space:]]*etapa[[:space:]]\+[a-z]\+[[:space:]]\+\(\(pruebas\|infra\)\/[A-Za-z0-9_\/.-]*\.\(sh\|py\)\).*/\1/p' "$local_sh" | sort -u)
[ -n "$scripts" ] || mal "no se encontraron etapas de scripts en $local_sh (¿cambió su formato?)"
for s in $scripts; do
  if grep -qF "$s" "$ci"; then ok "ci.yml ejecuta $s"; else mal "ci.yml no ejecuta $s, que ci-local.sh sí ejecuta"; fi
done

# 2. persist-credentials.
checkouts=$(grep -c 'uses: actions/checkout' "$ci"); sin_cred=$(grep -c 'persist-credentials: false' "$ci")
if [ "$checkouts" -gt 0 ] && [ "$checkouts" -eq "$sin_cred" ]; then ok "los $checkouts checkout llevan persist-credentials: false"
else mal "hay $checkouts checkout y $sin_cred con persist-credentials: false"; fi

# 3. Bucle de Trivy: acumula y falla al final.
paso=$(awk '/- name: Trivy/{f=1;print;next} f&&/^      - /{exit} f{print}' "$ci")
if [ -z "$paso" ]; then mal "no se encontró el paso de Trivy en ci.yml"
elif echo "$paso" | grep -qE '\|\| *rc=1' && echo "$paso" | grep -qE 'exit "?\$rc"?|return "?\$rc"?'; then ok "el bucle de Trivy acumula el código de salida y falla al final"
else mal "el bucle de Trivy no acumula el código de salida (se detendría en la primera imagen con hallazgos)"; fi

# 4. Restos de HS256.
restos=$(grep -ln 'CLAVE_SA_0' "$ci" "$raiz"/pruebas/ejecutar_*.sh 2>/dev/null | sed "s|$raiz/||" | tr '\n' ' ')
if [ -z "$restos" ]; then ok "ningún resto de CLAVE_SA_0X en ci.yml ni en los ejecutores de pruebas"; else mal "quedan CLAVE_SA_0X en: $restos"; fi

# 5. Los scripts citados como comando existen.
citados=$( { sed -n 's/^[[:space:]]*etapa[[:space:]]\+[a-z]\+[[:space:]]\+\(\(pruebas\|infra\)\/[A-Za-z0-9_\/.-]*\.\(sh\|py\)\).*/\1/p' "$local_sh"
            grep -vE '^[[:space:]]*#' "$ci" | grep -oE '(pruebas|infra)/[A-Za-z0-9_/.-]+\.(sh|py)' ; } | sort -u)
if [ -z "$citados" ]; then mal "no se encontraron scripts citados en ci.yml ni en $local_sh (¿cambió su formato?)"; else
  faltan=""
  for s in $citados; do [ -e "$raiz/$s" ] || faltan="$faltan $s"; done
  if [ -z "$faltan" ]; then ok "los $(echo "$citados" | wc -l) scripts citados por ci.yml y ci-local.sh existen"
  else mal "se citan scripts que no existen:$faltan"; fi
  no_exec=""
  for s in $citados; do [ -x "$raiz/$s" ] || no_exec="$no_exec $s"; done
  if [ -z "$no_exec" ]; then ok "todos los scripts citados tienen permiso de ejecución"
  else mal "sin permiso de ejecución:$no_exec"; fi
fi

# 6. DT-67: Semgrep con reglas fijadas y métricas desactivadas en los tres lugares que lo ejecutan.
programado="$raiz/.github/workflows/seguridad-programada.yml"
for f in "$ci" "$local_sh" "$programado"; do
  [ -f "$f" ] || { mal "falta $f"; continue; }
  if grep -q 'semgrep scan --config p/python --config p/django --config p/dockerfile --metrics=off' "$f"; then
    ok "$(basename "$f"): Semgrep con reglas fijadas y --metrics=off"
  else
    mal "$(basename "$f"): Semgrep sin reglas fijadas o con métricas activas"
  fi
  grep -q -- '--config auto' "$f" && mal "$(basename "$f"): sigue usando --config auto"
done

# 7. DT-73: la limpieza de refresh vencidos usa el rol de migraciones, nunca svc_django (sin DELETE).
limpieza="$raiz/infra/scripts/limpiar-tokens.sh"
if [ -x "$limpieza" ] && grep -q 'flushexpiredtokens' "$limpieza" \
   && grep -q 'DB_USER=migraciones_nucleo' "$limpieza" && ! grep -q 'svc_django' "$limpieza" \
   && [ -f "$raiz/infra/quadlet/limpiar-tokens.timer" ]; then
  ok "limpieza de tokens programada con el rol de migraciones"
else
  mal "falta la limpieza de tokens programada o usa un rol con DELETE"
fi

# Un `name:` con «: » sin comillas deja el workflow inválido: GitHub lo marca «failure» sin jobs ni logs (visto el 2026-12-20).
for f in "$raiz"/.github/workflows/*.yml; do
  if python3 -c "import sys,yaml; yaml.safe_load(open(sys.argv[1]))" "$f" 2>/dev/null; then ok "$(basename "$f") es YAML válido"
  else mal "$(basename "$f") no es YAML válido (GitHub no arrancaría el workflow)"; fi
done

if [ "$fallos" -eq 0 ]; then echo "paridad del CI: todo en orden"; else echo "paridad del CI: $fallos fallo(s)"; exit 1; fi
