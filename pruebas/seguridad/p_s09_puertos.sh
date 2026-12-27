#!/bin/bash
# P-S09 (RNF-01, ADR 0004): por defecto la pila local no publica NADA a la red. El proxy escucha solo en 127.0.0.1; los técnicos
# entran por Render. Se comprueba la configuración (los Quadlet) y lo que de verdad responde: se escanea la IP de la interfaz de
# red (no 127.0.0.1), como lo vería otra máquina, y se clasifica cada puerto por el proceso dueño. Los puertos de procesos ajenos
# al proyecto (p. ej. el sistema operativo) se informan, no se juzgan.
# Demo por hotspot, con el proxy abierto a propósito: IP_ESCANEADA=10.42.0.1 PUERTO_PROXY=8443 pruebas/seguridad/p_s09_puertos.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
esperado="${PUERTO_PROXY:-}"

abiertas=$(grep -H '^PublishPort=' "$raiz"/infra/quadlet/*.container | grep -v ':PublishPort=127\.0\.0\.1:' || true)
[ -z "$abiertas" ] || { echo "P-S09: FALLA, un Quadlet publica fuera de 127.0.0.1:"; echo "$abiertas" | sed "s|^$raiz/|  |"; exit 1; }

command -v nmap >/dev/null || { echo "sin nmap: no se puede escanear"; exit 2; }
ip="${IP_ESCANEADA:-$(ip -4 route get 1.1.1.1 2>/dev/null | sed -n 's/.* src \([0-9.]*\).*/\1/p' | head -1)}"
[ -n "$ip" ] || { echo "sin interfaz de red: no se puede escanear"; exit 2; }
abiertos=$(nmap -Pn -p- --open -T4 "$ip" -oG - 2>/dev/null | sed -n 's/.*Ports: //p' | tr ',' '\n' | sed 's/^ *//;s|/.*||' | grep -E '^[0-9]+$' | sort -n)
proyecto=""; ajenos=""
for p in $abiertos; do
  dueno=$(ss -ltnpH "( sport = :$p )" 2>/dev/null | grep -o 'users:(("[^"]*"' | head -1 | sed 's/.*(("//;s/"//')
  case "$dueno" in rootlessport*|conmon*|podman*|pasta*) proyecto="$proyecto $p" ;; *) ajenos="$ajenos $p(${dueno:-sistema})" ;; esac
done
echo "IP escaneada: $ip"
echo "Puertos publicados por contenedores del proyecto:${proyecto:- ninguno}"
echo "Puertos de procesos ajenos al proyecto (informativo):${ajenos:- ninguno}"
[ "${proyecto# }" = "$esperado" ] && echo "P-S09: del proyecto responde ${esperado:-nada}" ||
  { echo "P-S09: FALLA (esperado: ${esperado:-nada expuesto})"; exit 1; }
