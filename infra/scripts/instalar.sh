#!/bin/bash
# Enlaza los Quadlet del repositorio al directorio de systemd de usuario y recarga (ADR 0005).
set -euo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
destino="${XDG_CONFIG_HOME:-$HOME/.config}/containers/systemd"
# DT-126: Quadlet solo lee contenedores, redes y volúmenes; los .timer y .service son unidades de systemd y van en otra carpeta.
unidades="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
mkdir -p "$destino" "$unidades"
temporizadores=()
for f in "$raiz"/infra/quadlet/*; do
  n=$(basename "$f")
  case "$n" in
    *.timer|*.service)
      [ -L "$destino/$n" ] && rm "$destino/$n"   # enlace que dejó la instalación anterior
      ln -sfn "$f" "$unidades/$n"
      [[ $n == *.timer ]] && temporizadores+=("$n") ;;
    *) ln -sfn "$f" "$destino/$n" ;;
  esac
done
systemctl --user daemon-reload
systemctl --user enable --now "${temporizadores[@]}"
echo "Quadlet instalados en $destino; temporizadores activos: ${temporizadores[*]}"

# DT-122: el proxy necesita ver la IP real del cliente. Afecta a todos los contenedores rootless de este usuario.
ajustes="${XDG_CONFIG_HOME:-$HOME/.config}/containers/containers.conf.d"
mkdir -p "$ajustes"
if [ ! -e "$ajustes/50-fabpilot-red.conf" ]; then
  ln -s "$raiz/infra/podman/50-fabpilot-red.conf" "$ajustes/50-fabpilot-red.conf"
  echo "Red rootless: se enlazó 50-fabpilot-red.conf. Rige tras parar TODOS los contenedores (o reiniciar el equipo);"
  echo "compruébalo con pruebas/seguridad/ip_de_origen.sh"
fi
