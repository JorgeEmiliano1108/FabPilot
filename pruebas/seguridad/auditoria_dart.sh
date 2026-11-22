#!/bin/bash
# Auditoría de dependencias de la app (DT-41; A03:2025, A06:2025). Lee `app/pubspec.lock` y lo pasa por Trivy, que consulta la base
# de vulnerabilidades: necesita red. Falla si hay una vulnerabilidad conocida con corrección disponible, o si la auditoría no pudo
# ejecutarse; no hay ninguna lista de excepciones. Solo se revisan CRITICAL y HIGH, igual que las imágenes de `ci.yml`.
# No hace falta Flutter: el archivo de bloqueo está versionado y Trivy lo lee sin resolver paquetes.
# Versión de Trivy: 0.76.1, la misma que usa `ci.yml` y `seguridad-programada.yml`.
# RUNTIME y AUDITAR_APP existen solo para probar que esta prueba detecta un fallo. Uso: pruebas/seguridad/auditoria_dart.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"; TRIVY=0.76.1
app="${AUDITAR_APP:-$raiz/app}"
runtime="${RUNTIME:-}"
if [ -z "$runtime" ]; then
  if command -v podman >/dev/null 2>&1; then runtime=podman
  elif command -v docker >/dev/null 2>&1; then runtime=docker
  else echo "FALLA  hace falta podman o docker"; exit 1; fi
fi
[ -f "$app/pubspec.lock" ] || { echo "FALLA  no existe $app/pubspec.lock"; exit 1; }

# Podman sin SELinux reetiquetando el repositorio; Docker no entiende --security-opt label=disable en todos los casos.
opciones=(--rm -v "$app:/w:ro")
[ "$runtime" = podman ] && opciones+=(--security-opt label=disable)

echo "=== trivy: dependencias de la app"
"$runtime" run "${opciones[@]}" "docker.io/aquasec/trivy:$TRIVY" \
  fs --scanners vuln --severity CRITICAL,HIGH --exit-code 1 --ignore-unfixed /w
rc=$?
if [ "$rc" -eq 0 ]; then echo "auditoría de la app: sin vulnerabilidades altas ni críticas con corrección"; else echo "auditoría de la app: fallo (rc=$rc)"; fi
exit "$rc"
