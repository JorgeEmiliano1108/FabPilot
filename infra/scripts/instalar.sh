#!/bin/bash
# Enlaza los Quadlet del repositorio al directorio de systemd de usuario y recarga (ADR 0005).
set -euo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
destino="${XDG_CONFIG_HOME:-$HOME/.config}/containers/systemd"
mkdir -p "$destino"
for f in "$raiz"/infra/quadlet/*; do ln -sf "$f" "$destino/$(basename "$f")"; done
systemctl --user daemon-reload
echo "Quadlet instalados en $destino"
