#!/bin/bash
# Los servicios FastAPI corren con un solo proceso de uvicorn (DT-97). La lib de seguridad consume cada `jti` en una caché del proceso:
# con varios workers, un token reenviado entraría una vez en cada uno. Si algún día hacen falta más procesos, la caché tiene que pasar
# a ser compartida (como la del núcleo, en PostgreSQL) antes de quitar esta guarda. Uso: pruebas/seguridad/servicios_un_proceso.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../lib/comun.sh"
for f in "$raiz"/servicios/*/Containerfile; do
  s=$(basename "$(dirname "$f")")
  cmd=$(grep -E '^(CMD|ENTRYPOINT)' "$f" | tail -1)
  if [ -z "$cmd" ]; then mal "$s: sin CMD"; continue; fi
  if grep -qE -- '--workers|gunicorn' <<<"$cmd"; then mal "$s: arranca con varios procesos ($cmd)"
  else ok "$s: un solo proceso de uvicorn"; fi
done
grep -rqE 'WEB_CONCURRENCY|UVICORN_WORKERS' "$raiz"/infra/quadlet/ms-*.container 2>/dev/null && mal "un Quadlet de servicio fija varios workers por entorno"
if [ "$fallos" -eq 0 ]; then echo "servicios de un proceso: todo en orden"; else echo "servicios de un proceso: $fallos fallo(s)"; exit 1; fi
