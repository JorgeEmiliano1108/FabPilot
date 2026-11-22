#!/bin/bash
# Genera un SBOM CycloneDX de cada imagen propia (DT-09, cadena de suministro). Complementa a Trivy: el SBOM
# permite saber QUÉ dependencias hay, no solo si tienen vulnerabilidades conocidas. Sin red, sin secretos.
# Uso: infra/scripts/sbom.sh   →   docs/seguridad/sbom/<componente>.cyclonedx.json
set -euo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
destino="$raiz/docs/seguridad/sbom"
mkdir -p "$destino"
for c in proxy nucleo ms-telemetria ms-prediccion ms-agentes simulador; do
  img="localhost/fabpilot-$c:dev"
  podman image exists "$img" >/dev/null 2>&1 || { echo "FALTA  no existe $img (constrúyela primero)"; exit 1; }
  rm -f "$destino/.tmp-$c.tar"            # podman save no sobrescribe
  podman save "$img" -o "$destino/.tmp-$c.tar"
  podman run --rm --security-opt label=disable -v "$destino:/w" docker.io/aquasec/trivy:0.76.1 \
    image --format cyclonedx --output "/w/$c.cyclonedx.json" --input "/w/.tmp-$c.tar" >/dev/null 2>&1
  rm -f "$destino/.tmp-$c.tar"
  echo "SBOM  $c: $c.cyclonedx.json"
done
