#!/bin/bash
# La puerta de Trivy detecta lo que dice detectar (DT-119; A03:2025). Del 2026-12-06 al 2026-12-21 el CI pasó a `trivy filesystem`
# un .tar que no abría: informaba «Not scanned» y salía en verde. Aquí se le dan informes de muestra al evaluador y se exige que
# rechace el que no analizó nada. No necesita Podman ni red. Uso: pruebas/seguridad/trivy_detecta.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
source "$raiz/pruebas/lib/comun.sh"
tmp=$(mktemp -d); trap 'rm -rf -- "$tmp"' EXIT

caso() {  # nombre  código-esperado  texto-esperado  informe-JSON
  local salida rc
  printf '%s' "$4" > "$tmp/informe.json"
  salida=$(python3 "$raiz/pruebas/seguridad/evaluar_trivy.py" muestra "$tmp/informe.json" 2>&1); rc=$?
  if [ "$rc" -eq "$2" ] && grep -qF -- "$3" <<<"$salida"; then ok "$1"
  else mal "$1 (rc=$rc, se esperaba $2 y «$3»)"; sed 's/^/         /' <<<"$salida"; fi
}

paquetes='"Class":"os-pkgs","Target":"debian","Packages":[{"Name":"libc6"}]'
caso "rechaza un informe sin ningún objetivo analizado" 1 "no analizó" '{"SchemaVersion":2}'
caso "rechaza un informe que solo buscó secretos" 1 "no analizó" '{"Results":[{"Class":"secret","Target":"/w/x.tar"}]}'
caso "acepta paquetes analizados sin hallazgos" 0 "1 paquetes analizados" "{\"Results\":[{$paquetes}]}"
caso "rechaza una vulnerabilidad y la nombra" 1 "CVE-0000-1" \
  "{\"Results\":[{$paquetes,\"Vulnerabilities\":[{\"VulnerabilityID\":\"CVE-0000-1\",\"PkgName\":\"libc6\",\"Severity\":\"HIGH\",\"InstalledVersion\":\"1\",\"FixedVersion\":\"2\"}]}]}"
caso "rechaza un secreto dentro de la imagen" 1 "private-key" \
  "{\"Results\":[{$paquetes},{\"Class\":\"secret\",\"Target\":\"/app/k\",\"Secrets\":[{\"RuleID\":\"private-key\",\"Severity\":\"HIGH\"}]}]}"
caso "rechaza un informe ilegible" 1 "no se pudo leer" 'no es JSON'

if [ "$fallos" -eq 0 ]; then echo "detección de Trivy: todo en orden"; else echo "detección de Trivy: $fallos fallo(s)"; exit 1; fi
