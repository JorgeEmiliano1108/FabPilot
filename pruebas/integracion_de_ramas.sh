#!/bin/bash
# WP-01b / ADR 0056: `area/observabilidad` se absorberá POR CAPACIDADES, no por linaje.
# Un merge directo tiene 33 conflictos y resolverlo con `--ours`/`--theirs` perdería la auditoría
# de `area/app` o la correlación de la otra rama. Este gate mide lo que de verdad importa:
#  1. C-02 genera y propaga X-Request-ID                    (correlacion.sh)
#  2. C-02 escribe acceso JSON con ese ID y sin PII         (log_json.sh)
#  3. los secretos se montan sobre tmpfs                    (modo_de_produccion.sh)
#  4. el `kid` se sanea y el 429 se audita                  (verificador + tests)
#  5. el release se firma sin debug y API_URL es obligatoria (gradle + cliente)
# No arranca contenedores. Uso: pruebas/integracion_de_ramas.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/.." && pwd)"
fallos=0
ok(){ echo "OK     $1"; }
mal(){ echo "FALLA  $1"; fallos=$((fallos + 1)); }

# 1, 2 y 3: delegamos en los gates específicos para no duplicar aserciones.
for g in pruebas/seguridad/correlacion.sh pruebas/seguridad/log_json.sh pruebas/seguridad/modo_de_produccion.sh; do
  if bash "$raiz/$g" >/dev/null 2>&1; then ok "$g"; else mal "$g"; fi
done

# 4: las capacidades de seguridad portadas desde `area/observabilidad` viven en la fuente única.
verificador="$raiz/libs/seguridad_servicio/seguridad_servicio/verificador.py"
grep -q 'def sanear_identificador' "$verificador" \
  && ok 'el kid se sanea antes de registrarse' \
  || mal 'falta el saneado del kid'
grep -q '429: "limite_de_ritmo"' "$verificador" \
  && ok 'el 429 se registra como límite de ritmo' \
  || mal 'el 429 no se registra'
grep -q '"solicitud"' "$raiz/libs/seguridad_servicio/seguridad_servicio/correlacion.py" \
  && ok 'se conserva la correlación de area/app' \
  || mal 'se perdió la correlación de area/app'

# 5: F-02 sin regresión de UX (timeouts, TLS y parches siguen en cliente_api.dart).
gradle="$raiz/app/android/app/build.gradle.kts"
grep -q 'key.properties' "$gradle" && grep -q 'exigirFirmaDeRelease' "$gradle" \
  && ok 'release exige key.properties, nunca la clave debug' \
  || mal 'release no exige firma propia'
grep -q 'isNot(contains' "$raiz/app/test/arquitectura/compilacion_android_test.dart" \
  && ok 'hay prueba de firma de release' \
  || mal 'falta la prueba de firma'
api="$raiz/app/lib/nucleo/red/cliente_api.dart"
grep -q 'validarUrlDelProxy' "$api" \
  && ok 'API_URL se valida antes de crear el cliente' \
  || mal 'API_URL no se valida'
for conservar in 'TiempoAgotado' 'ErrorDeCertificado' 'getTexto' 'timeoutLargo'; do
  grep -q "$conservar" "$api" \
    && ok "se conserva $conservar de area/app" \
    || mal "se perdió $conservar de area/app"
done

if [ "$fallos" -eq 0 ]; then
  echo 'integración por capacidades: todo en orden'
  echo ' area/observabilidad queda absorbida en 77927ba (no fusionada) — ADR 0056'
else
  echo "integración por capacidades: $fallos fallo(s)"
  exit 1
fi
