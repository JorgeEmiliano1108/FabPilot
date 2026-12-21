#!/bin/bash
# Enlaza los Quadlet del repositorio al directorio de systemd de usuario y recarga (ADR 0005).
set -euo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
destino="${XDG_CONFIG_HOME:-$HOME/.config}/containers/systemd"
mkdir -p "$destino"
for f in "$raiz"/infra/quadlet/*; do ln -sf "$f" "$destino/$(basename "$f")"; done
systemctl --user daemon-reload
echo "Quadlet instalados en $destino"

# DT-122: el proxy necesita ver la IP real del cliente. Afecta a todos los contenedores rootless de este usuario.
ajustes="${XDG_CONFIG_HOME:-$HOME/.config}/containers/containers.conf.d"
mkdir -p "$ajustes"
if [ ! -e "$ajustes/50-fabpilot-red.conf" ]; then
  ln -s "$raiz/infra/podman/50-fabpilot-red.conf" "$ajustes/50-fabpilot-red.conf"
  echo "Red rootless: se enlazó 50-fabpilot-red.conf. Rige tras parar TODOS los contenedores (o reiniciar el equipo);"
  echo "compruébalo con pruebas/seguridad/ip_de_origen.sh"
fi
