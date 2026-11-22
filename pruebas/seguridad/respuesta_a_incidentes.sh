#!/bin/bash
# DT-42: canal de reporte y guía de respuesta verificables (no prosa muerta). Comprueba que SECURITY.md y la
# guía existen, que los TRES escenarios del criterio están documentados y que los comandos que citan son ejecutables
# o están en el repositorio. Uso: pruebas/seguridad/respuesta_a_incidentes.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"; fallos=0; source "$raiz/pruebas/lib/comun.sh"
seg="$raiz/SECURITY.md"; guia="$raiz/docs/seguridad/respuesta-a-incidentes.md"

for f in "$seg" "$guia"; do
  [ -s "$f" ] && ok "existe $(basename "$f")" || { mal "falta $(basename "$f")"; continue; }
done
[ -f "$seg" ] || exit 1
[ -f "$guia" ] || exit 1

# Canal de reporte: un correo o URL concreta, no «contacta al equipo».
if grep -qiE '[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}|https?://' "$seg"; then ok "SECURITY.md da un canal de reporte concreto"
else mal "SECURITY.md sin canal de reporte concreto"; fi

# Los tres escenarios del criterio DT-42, con comandos reales citados.
escenarios=(
  "aislar PYME|de(pyme)|PymeManager"
  "rotar secretos|podman secret rm|secretos.sh"
  "rotar claves SA|jwt_sa02_privada|publica"
  "revocar refresh|flushexpiredtokens|blacklist"
)
for e in "${escenarios[@]}"; do
  nombre="${e%%|*}"; resto="${e#*|}"; a="${resto%%|*}"; b="${resto##*|}"
  if grep -q "$a" "$guia" && grep -q "$b" "$guia"; then ok "guía cubre: $nombre"
  else mal "guía no cubre: $nombre (esperaba '$a' y '$b')"; fi
done

# Todo script citado en la guía existe en el repo.
citados=$(grep -oE '(pruebas|infra)/[A-Za-z0-9_/.-]+\.(sh|py)' "$guia" | sort -u)
for s in $citados; do [ -e "$raiz/$s" ] || mal "la guía cita un script inexistente: $s"; done
[ -n "$citados" ] && ok "la guía cita $(echo "$citados" | wc -l) script(s) existente(s)"

fin "respuesta a incidentes"
