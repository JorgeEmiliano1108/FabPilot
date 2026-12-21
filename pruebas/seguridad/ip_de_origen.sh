#!/bin/bash
# DT-122: el núcleo debe ver IP distintas para orígenes distintos. Pila VIVA, solo lectura (dos peticiones sin credenciales
# que responden 401). Uso: pruebas/seguridad/ip_de_origen.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
source "$raiz/pruebas/lib/comun.sh"
red=$(hostname -I 2>/dev/null | awk '{print $1}')
[ -n "$red" ] || { echo "OMITIDA: el equipo no tiene una IP de red además de loopback"; exit 0; }

ip_vista() {  # ip_vista <host> → IP que registró el núcleo para esa petición
  local id
  id=$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')
  curl -sk -m8 -o /dev/null -H "X-Request-ID: $id" "https://$1:8443/api/v1/hoy/" || return 1
  sleep 1
  podman logs --since 30s django 2>&1 | grep -F "$id" | grep -F 'solicitud_denegada' | sed -nE 's/.*"ip": "([^"]+)".*/\1/p' | head -1
}

local_=$(ip_vista 127.0.0.1); externa=$(ip_vista "$red")
if [ -z "$local_" ] || [ -z "$externa" ]; then mal "no se pudo leer la IP en los registros del núcleo (¿pila en marcha?)"
elif [ "$local_" = "$externa" ]; then mal "el núcleo ve la misma IP ($local_) desde 127.0.0.1 y desde $red"
elif [ "$externa" != "$red" ]; then mal "desde $red el núcleo ve $externa: la IP de origen no se conserva"
else ok "el núcleo conserva la IP de origen: $externa desde la red, $local_ desde el propio equipo"
fi
[ "$fallos" -eq 0 ] || exit 1
