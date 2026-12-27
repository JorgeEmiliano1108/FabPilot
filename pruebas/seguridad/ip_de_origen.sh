#!/bin/bash
# DT-122: el núcleo debe ver IP distintas para clientes distintos y la IP real de un cliente externo. Pila VIVA; solo lectura
# (peticiones sin credenciales que responden 401). El cliente externo es un contenedor desechable de Docker: `pasta` traduce
# todo lo que nace en direcciones del propio equipo, así que desde ellas no se puede comprobar. Sin Docker ni su imagen, esa
# parte se omite y se comprueba desde otro equipo. Uso: pruebas/seguridad/ip_de_origen.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
source "$raiz/pruebas/lib/comun.sh"
red=$(hostname -I 2>/dev/null | awk '{print $1}')
[ -n "$red" ] || { echo "OMITIDA: el equipo no tiene una IP de red además de loopback"; exit 0; }
ss -ltnH '( sport = :8443 )' | grep -qE "(0\.0\.0\.0|\*|\[::\]|${red//./\\.}):8443" ||
  { echo "OMITIDA: el proxy no escucha en $red (solo en este equipo, ADR 0004); ábrelo como para el hotspot y repite"; exit 0; }
imagen=aquasec/trivy:0.76.1

marca() { od -An -N16 -tx1 /dev/urandom | tr -d ' \n'; }
ip_registrada() {  # ip_registrada <X-Request-ID> → IP que anotó el núcleo
  sleep 1
  podman logs --since 60s django 2>&1 | grep -F "$1" | grep -F 'solicitud_denegada' | sed -nE 's/.*"ip": "([^"]+)".*/\1/p' | head -1
}
ip_vista() {  # ip_vista <destino>
  local id; id=$(marca)
  curl -sk -m8 -o /dev/null -H "X-Request-ID: $id" "https://$1:8443/api/v1/hoy/" || return 1
  ip_registrada "$id"
}

local_=$(ip_vista 127.0.0.1); propia=$(ip_vista "$red")
if [ -z "$local_" ] || [ -z "$propia" ]; then mal "no se pudo leer la IP en los registros del núcleo (¿pila en marcha?)"
elif [ "$local_" = "$propia" ]; then mal "el núcleo ve la misma IP ($local_) desde 127.0.0.1 y desde $red"
else ok "el núcleo distingue los orígenes del propio equipo ($local_ y $propia)"
fi

if command -v docker >/dev/null 2>&1 && timeout 10 docker image inspect "$imagen" >/dev/null 2>&1; then
  id=$(marca)
  cliente=$(timeout 60 docker run --rm --pull never --entrypoint sh "$imagen" -c "ip -4 -o addr show eth0 | awk '{print \$4}' | cut -d/ -f1
    wget -q -O /dev/null --no-check-certificate --header 'X-Request-ID: $id' https://$red:8443/api/v1/hoy/ >/dev/null 2>&1 || true")
  vista=$(ip_registrada "$id")
  if [ -n "$cliente" ] && [ "$vista" = "$cliente" ]; then ok "un cliente externo llega con su IP real ($vista)"
  else mal "el cliente externo tiene $cliente y el núcleo ve ${vista:-nada}"
  fi
else
  echo "OMITIDA: sin Docker o sin $imagen no se prueba un cliente externo; hazlo desde otro equipo"
fi
[ "$fallos" -eq 0 ] || exit 1
