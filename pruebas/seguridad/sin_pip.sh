#!/bin/bash
# Imágenes de ejecución sin gestor de paquetes (PL-18; CQ-08, RNF-04, principio de mínimo privilegio). Construye la etapa final de las
# cinco imágenes Python con etiqueta propia (:sinpip, no toca :dev) y comprueba que: `python -m pip` falla, `ensurepip` no existe, no
# queda ningún archivo de pip (binarios, paquete, dist-info ni sus copias de msgpack y urllib3 con CVE) y la aplicación sigue importando.
# Uso: pruebas/seguridad/sin_pip.sh [componente...]   (por defecto, los cinco)
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"; etq=sinpip
declare -A CTX=( [nucleo]=nucleo [ms-telemetria]=servicios/ms-telemetria [ms-prediccion]=servicios/ms-prediccion [ms-agentes]=servicios/ms-agentes [simulador]=simulador )
declare -A PY=( [nucleo]=/app/.venv/bin/python [ms-telemetria]=/app/.venv/bin/python [ms-prediccion]=/app/.venv/bin/python [ms-agentes]=/app/.venv/bin/python [simulador]=/usr/local/bin/python )
declare -A IMPORTAR=(
  [nucleo]="django, rest_framework, rest_framework_simplejwt, jwt, gunicorn"
  [ms-telemetria]="fastapi, uvicorn, jwt, sqlalchemy, alembic, ms_telemetria.arranque.principal"
  [ms-prediccion]="fastapi, uvicorn, jwt, ms_prediccion.arranque.principal"
  [ms-agentes]="fastapi, uvicorn, jwt, langgraph, ms_agentes.arranque.principal"
  [simulador]="simulador" )
fallos=0; ok(){ echo "OK     $1"; }; mal(){ echo "FALLA  $1"; fallos=$((fallos + 1)); }
restos='
import os
for raiz in ("/usr/local", "/app/.venv"):
    for d, ds, fs in os.walk(raiz):
        for n in ds + fs:
            if n in ("pip", "pip3", "ensurepip") or n.startswith("pip3.") or (n.startswith("pip-") and n.endswith(".dist-info")):
                print(os.path.join(d, n))
'
componentes=("$@"); [ ${#componentes[@]} -gt 0 ] || componentes=(nucleo ms-telemetria ms-prediccion ms-agentes simulador)
for c in "${componentes[@]}"; do
  [ -n "${CTX[$c]:-}" ] || { mal "componente desconocido: $c"; continue; }
  img="localhost/fabpilot-$c:$etq"
  podman build -q -t "$img" "$raiz/${CTX[$c]}" >/dev/null 2>&1 || { mal "$c: no se pudo construir la imagen"; continue; }
  if podman run --rm --entrypoint /usr/local/bin/python "$img" -m pip --version >/dev/null 2>&1; then mal "$c: python -m pip funciona"; else ok "$c: python -m pip falla"; fi
  if podman run --rm --entrypoint /usr/local/bin/python "$img" -c "import ensurepip" >/dev/null 2>&1; then mal "$c: ensurepip existe y podría reinstalar pip"; else ok "$c: ensurepip no existe"; fi
  encontrados=$(podman run --rm --entrypoint /usr/local/bin/python "$img" -c "$restos" 2>&1)
  if [ -z "$encontrados" ]; then ok "$c: ningún archivo de pip en /usr/local ni en /app/.venv"
  else mal "$c: quedan archivos de pip ($(echo "$encontrados" | wc -l)), por ejemplo: $(echo "$encontrados" | head -3 | tr '\n' ' ')"; fi
  if podman run --rm --entrypoint "${PY[$c]}" "$img" -c "import ${IMPORTAR[$c]}" >/dev/null 2>&1; then ok "$c: la aplicación importa (${IMPORTAR[$c]})"
  else mal "$c: la aplicación ya no importa (${IMPORTAR[$c]})"; fi
done
if [ "$fallos" -eq 0 ]; then echo "sin pip: todo en orden"; else echo "sin pip: $fallos fallo(s)"; exit 1; fi
