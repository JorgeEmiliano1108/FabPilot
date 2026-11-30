#!/bin/bash
# A08:2025 / DT-09: las imágenes propias se fijan por contenido, nunca por la etiqueta mutable `:dev`.
# `infra/imagenes.sha256` es la línea base: se actualiza en cada release, no en cada commit de código.
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
manifest="$raiz/infra/imagenes.sha256"
fallos=0

for unidad in "$raiz"/infra/quadlet/*.container; do
  imagen=$(grep -m1 '^Image=' "$unidad" | cut -d= -f2-)
  case "$imagen" in
    localhost/fabpilot-*:dev)
      echo "FALLA  $(basename "$unidad"): usa la etiqueta mutable $imagen"
      fallos=$((fallos + 1)) ;;
  esac
done

if [ ! -f "$manifest" ]; then
  echo "FALLA  falta infra/imagenes.sha256"
  exit 1
fi

while read -r nombre digest; do
  case "$nombre" in ""|\#*) continue ;; esac
  case "$digest" in
    sha256:????????????????????????????????????????????????????????????????) ;;
    *) echo "FALLA  $nombre: digest no válido ($digest)"; fallos=$((fallos + 1)); continue ;;
  esac
  # En CI los builds no son reproducibles mientras haya `apk upgrade`/`apt-get upgrade`
  # en el Containerfile: se verifica solo la configuración. En local se exige la imagen.
  if [ "${SOLO_CONFIGURACION:-0}" != 1 ] && ! podman image inspect "$digest" >/dev/null 2>&1; then
    echo "FALLA  $nombre: la imagen $digest no está construida localmente"
    fallos=$((fallos + 1))
  fi
done < "$manifest"

if [ "$fallos" -eq 0 ]; then
  echo "imágenes por digest: todo en orden"
else
  echo "imágenes por digest: $fallos fallo(s)"
  exit 1
fi
