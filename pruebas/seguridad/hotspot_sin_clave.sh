#!/bin/bash
# hotspot.sh no lleva una clave Wi-Fi por defecto ni imprime la que recibe. `nmcli` e `ip` son falsos: no toca la red.
# Uso: pruebas/seguridad/hotspot_sin_clave.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
source "$raiz/pruebas/lib/comun.sh"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT

printf '#!/bin/bash\necho "$@" >>"%s/llamadas"\n' "$tmp" >"$tmp/nmcli"
printf '#!/bin/bash\n[ -f "%s/llamadas" ] && echo "3: wlp57s0 inet 10.42.0.1/24"; exit 0\n' "$tmp" >"$tmp/ip"
printf '#!/bin/bash\nexit 0\n' >"$tmp/sleep"
chmod +x "$tmp/nmcli" "$tmp/ip" "$tmp/sleep"
lanzar() { rm -f "$tmp/llamadas"; env -u FABPILOT_WIFI_PASSWORD "$@" PATH="$tmp:$PATH" bash "$raiz/infra/scripts/hotspot.sh" 2>&1; }

lanzar >/dev/null
if grep -q ' password ' "$tmp/llamadas"; then mal "sin FABPILOT_WIFI_PASSWORD se usa una clave fija"; else ok "sin clave dada, NetworkManager genera una aleatoria"; fi

clave="clave-de-prueba-$$"
salida=$(lanzar FABPILOT_WIFI_PASSWORD="$clave")
if grep -q "password $clave" "$tmp/llamadas"; then ok "la clave dada llega a NetworkManager"; else mal "la clave dada no se usa"; fi
if grep -q "$clave" <<<"$salida"; then mal "el script imprime la clave"; else ok "la clave no se imprime"; fi
[ "$fallos" -eq 0 ] || exit 1
