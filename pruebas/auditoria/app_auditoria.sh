#!/bin/bash
# Auditoría desde la app en dispositivo real + suites de servicio.
# Uso: bash pruebas/auditoria/app_auditoria.sh
#      FABPILOT_CORREO=... FABPILOT_CLAVE=... bash pruebas/auditoria/app_auditoria.sh
# Evidencia: /tmp/opencode/auditoria/<fecha>/
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
disp="${DISPOSITIVO:-ZY22FWT7TP}"
salida="/tmp/opencode/auditoria/$(date +%Y%m%d-%H%M%S)"
mkdir -p "$salida"

echo "== Dispositivo =="
adb -s "$disp" get-state || exit 1
adb -s "$disp" shell settings put system accelerometer_rotation 0
adb -s "$disp" shell settings put system user_rotation 0
adb -s "$disp" logcat -c

echo "== Integración en el teléfono (datos falsos, sin escribir en servidor) =="
(cd "$raiz/app" && flutter test integration_test/app_auditoria_test.dart --device-id "$disp" --no-uninstall) \
  > "$salida/integracion.log" 2>&1
integration=$?
tail -12 "$salida/integracion.log"

echo "== Logcat filtrado =="
adb -s "$disp" logcat -d -v time > "$salida/logcat.txt"
grep -iE 'flutter|fabpilot|401|403|429|exception' "$salida/logcat.txt" | tail -30 > "$salida/logcat_filtrado.txt" || true
cat "$salida/logcat_filtrado.txt"

if [ -n "${FABPILOT_CORREO:-}" ] && [ -n "${FABPILOT_CLAVE:-}" ]; then
  echo "== UI contra Render (solo lectura) =="
  FABPILOT_CORREO="$FABPILOT_CORREO" FABPILOT_CLAVE="$FABPILOT_CLAVE" \
    bash "$raiz/pruebas/render/ui_telefono.sh" > "$salida/ui_render.log" 2>&1
  echo "ui_render=$? ($(grep -m1 'HTTP' "$salida/ui_render.log"))"
fi

echo "== Suites automáticas =="
podman run --rm --network datos-nucleo \
  -v "$raiz/nucleo/aplicaciones:/app/aplicaciones:z" \
  -v "$raiz/nucleo/tests:/app/tests:z" \
  -v "$raiz/nucleo/config:/app/config:z" \
  -v "$raiz/nucleo/nucleo_comun:/app/nucleo_comun:z" \
  -e DB_HOST=postgres-nucleo -e DB_USER=postgres -e DB_PASSWORD="${DB_PASSWORD:-}" \
  -e DJANGO_SECRET_KEY=clave-de-pruebas-de-al-menos-32-bytes \
  localhost/fabpilot-nucleo-pruebas:dev pytest -q > "$salida/nucleo.log" 2>&1
echo "nucleo=$? ($(tail -1 "$salida/nucleo.log"))"
(cd "$raiz/servicios/ms-agentes" && PATH="$PWD/.venv/bin:$PATH" .venv/bin/pytest -q) > "$salida/ms-agentes.log" 2>&1
echo "ms-agentes=$? ($(tail -1 "$salida/ms-agentes.log"))"
(cd "$raiz/app" && flutter test) > "$salida/flutter.log" 2>&1
echo "flutter=$? ($(tail -1 "$salida/flutter.log"))"

echo "== Contratos y arquitectura =="
bash "$raiz/pruebas/contratos_congelados.sh" > "$salida/contratos.log" 2>&1
echo "contratos=$? ($(tail -1 "$salida/contratos.log"))"
bash "$raiz/pruebas/ejecutar_arquitectura.sh" > "$salida/arquitectura.log" 2>&1
echo "arquitectura=$? ($(tail -1 "$salida/arquitectura.log"))"

echo "EVIDENCIA: $salida"
exit "$integration"
