#!/bin/bash
# DT-126: lo que instala `infra/scripts/instalar.sh` tiene que verlo alguien. Quadlet solo lee `.container`, `.network` y `.volume`
# de `containers/systemd`; los `.timer` y `.service` van en `systemd/user` y hay que habilitarlos. Antes iban todos a la carpeta de
# Quadlet y ningún temporizador (respaldo, lote de riesgo, avisos…) llegó a correr. Ejecuta el instalador sobre un directorio
# desechable con un `systemctl` falso: no toca tu sistema. Uso: pruebas/seguridad/unidades_instaladas.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"; d=$(mktemp -d); trap 'rm -rf "$d"' EXIT
source "$raiz/pruebas/lib/comun.sh"
mkdir -p "$d/bin" "$d/config/containers/systemd"
printf '#!/bin/bash\necho "$*" >>"%s/llamadas"\n' "$d" >"$d/bin/systemctl"; chmod +x "$d/bin/systemctl"
# Como quedó la instalación anterior: un temporizador enlazado donde nadie lo lee.
ln -s "$raiz/infra/quadlet/ms-prediccion.timer" "$d/config/containers/systemd/ms-prediccion.timer"

PATH="$d/bin:$PATH" XDG_CONFIG_HOME="$d/config" bash "$raiz/infra/scripts/instalar.sh" >/dev/null 2>&1 || mal "instalar.sh falló"

for f in "$raiz"/infra/quadlet/*; do
  n=$(basename "$f")
  case "$n" in
    *.timer|*.service) bien="$d/config/systemd/user/$n"; mal_sitio="$d/config/containers/systemd/$n" ;;
    *) bien="$d/config/containers/systemd/$n"; mal_sitio="$d/config/systemd/user/$n" ;;
  esac
  [ "$(readlink -f "$bien" 2>/dev/null)" = "$f" ] || mal "$n no está en $(basename "$(dirname "$(dirname "$bien")")")/$(basename "$(dirname "$bien")")"
  [ ! -e "$mal_sitio" ] && [ ! -L "$mal_sitio" ] || mal "$n quedó también en el sitio equivocado"
done
for t in "$raiz"/infra/quadlet/*.timer; do
  n=$(basename "$t")
  grep -qE "^--user enable --now .*\b$n\b" "$d/llamadas" 2>/dev/null || mal "$n no se habilita"
done
# DT-128: cada `--network` de un script de operación nombra una red declarada (`NetworkName`), no el archivo `.network`.
redes=" $(sed -n 's/^NetworkName=//p' "$raiz"/infra/quadlet/*.network | tr '\n' ' ') none "
while read -r guion red; do
  [[ $redes == *" $red "* ]] || mal "$guion pide la red «$red», que no existe"
done < <(cd "$raiz/infra/scripts" && grep -oHE -- '--network[ =][A-Za-z0-9_.-]+' *.sh | sed -E 's/:--network[ =]/ /')

[ "$fallos" -eq 0 ] && echo "unidades instaladas: todo en orden" || { echo "unidades instaladas: $fallos fallo(s)"; exit 1; }
