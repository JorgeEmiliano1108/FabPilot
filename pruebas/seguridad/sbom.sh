#!/bin/bash
# A03/A08:2025 — inventario de componentes (SBOM CycloneDX) de las 6 imágenes propias y de la app.
# La herramienta va fijada por digest. `sbom.sh --comprobar` solo verifica los artefactos.
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
syft="docker.io/anchore/syft@sha256:e97e20b6e6d1699c60296b66ab337941724f9bd06ac279d893eda89601fc4b2a"
salida="$raiz/sbom"
imagenes=(proxy nucleo ms-telemetria ms-prediccion ms-agentes ms-conocimiento ms-ingesta simulador)
componentes=("${imagenes[@]}" app)
comprobar=0
[ "${1:-}" = "--comprobar" ] && comprobar=1

fallos=0
if [ "$comprobar" -eq 0 ]; then
  mkdir -p "$salida"
  tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
  for c in "${imagenes[@]}"; do
    podman save "localhost/fabpilot-$c:dev" -o "$tmp/$c.tar" || { echo "FALLA  no se pudo guardar $c"; fallos=$((fallos + 1)); continue; }
    docker run --rm --security-opt label=disable --user "$(id -u):$(id -g)" --tmpfs "/tmp:uid=$(id -u),gid=$(id -g),mode=1777" -e HOME=/tmp -v "$tmp:/entrada:ro" -v "$salida:/salida" "$syft" \
      "docker-archive:/entrada/$c.tar" -o "cyclonedx-json=/salida/$c.cdx.json" >/dev/null 2>&1 \
      || { echo "FALLA  syft no generó el SBOM de $c"; fallos=$((fallos + 1)); }
  done
  docker run --rm --security-opt label=disable --user "$(id -u):$(id -g)" --tmpfs "/tmp:uid=$(id -u),gid=$(id -g),mode=1777" -e HOME=/tmp -v "$raiz/app:/entrada:ro" -v "$salida:/salida" "$syft" \
    "dir:/entrada" -o "cyclonedx-json=/salida/app.cdx.json" >/dev/null 2>&1 \
    || { echo "FALLA  syft no generó el SBOM de la app"; fallos=$((fallos + 1)); }
fi

for c in "${componentes[@]}"; do
  archivo="$salida/$c.cdx.json"
  if [ ! -s "$archivo" ]; then
    echo "FALLA  falta $archivo"; fallos=$((fallos + 1)); continue
  fi
  if ! python3 - "$archivo" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
assert d.get("bomFormat") == "CycloneDX" and len(d.get("components", [])) > 0
PY
  then echo "FALLA  $archivo no es un CycloneDX con componentes"; fallos=$((fallos + 1));
  else echo "OK     $c: $(python3 -c 'import json,sys; print(len(json.load(open(sys.argv[1]))["components"]))' "$archivo") componentes"; fi
done

if [ "$fallos" -eq 0 ]; then echo "SBOM: todo en orden"; else echo "SBOM: $fallos fallo(s)"; exit 1; fi
