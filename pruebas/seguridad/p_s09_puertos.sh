#!/bin/bash
# P-S09 (RNF-01): desde fuera solo responde el puerto del proxy. Se escanea la IP de la interfaz de red
# (no 127.0.0.1), como lo vería otra máquina, y se clasifica cada puerto por el proceso dueño.
# Los puertos de procesos ajenos al proyecto (p. ej. el sistema operativo) se informan, no se juzgan.
set -uo pipefail
esperado="${PUERTO_PROXY:-8443}"
ip=$(ip -4 route get 1.1.1.1 2>/dev/null | sed -n 's/.* src \([0-9.]*\).*/\1/p' | head -1)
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
[ "${proyecto# }" = "$esperado" ] && echo "P-S09: del proyecto solo responde $esperado" || { echo "P-S09: FALLA (esperado solo $esperado)"; exit 1; }
