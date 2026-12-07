#!/bin/bash
# F3/E2E: levanta C-10 y su pgvector real, importa el Manual del spike, lo aprueba y comprueba
# que la búsqueda devuelve el fragmento. No toca los contenedores de la pila existente.
set -euo pipefail
raiz="$(cd "$(dirname "$0")/.." && pwd)"; red=datos-conocimiento; pg=postgres-conocimiento; c10=ms-conocimiento
datos=/tmp/opencode/pg-conocimiento-e2e
imagen_pg=docker.io/pgvector/pgvector:pg18@sha256:38681dc6eaf55308e2a4c6de392d131652dcfac70e1263e35cd9b5ea3fe39782
imagen_c10=localhost/fabpilot-ms-conocimiento:dev

for s in pg_conocimiento_super pg_conocimiento_svc pg_conocimiento_mig jwt_sa02_publica; do
  podman secret exists "$s" >/dev/null 2>&1 || { echo "FALLA  falta el secreto $s"; exit 1; }
done

podman network exists "$red" >/dev/null 2>&1 || podman network create --internal "$red" >/dev/null
if ! podman ps --format '{{.Names}}' | grep -qx "$pg"; then
  podman rm -f "$pg" >/dev/null 2>&1 || true
  mkdir -p "$datos"; podman unshare chown 70:70 "$datos"
  podman run -d --name "$pg" --network "$red" --user 70 --cap-drop all --security-opt no-new-privileges \
    --tmpfs /tmp --tmpfs /run/postgresql -v "$datos:/var/lib/postgresql:z" \
    -v "$raiz/infra/postgres/init-servicio.sh:/docker-entrypoint-initdb.d/10-init-servicio.sh:ro,z" \
    -v "$raiz/infra/postgres/20-conocimiento.sh:/docker-entrypoint-initdb.d/20-conocimiento.sh:ro,z" \
    --secret=pg_conocimiento_super,type=mount,target=/run/secrets/pg_super \
    --secret=pg_conocimiento_svc,type=mount,target=/run/secrets/pg_svc \
    --secret=pg_conocimiento_mig,type=mount,target=/run/secrets/pg_mig \
    -e POSTGRES_PASSWORD_FILE=/run/secrets/pg_super -e DB_NAME=conocimiento \
    -e SVC_ROLE=svc_conocimiento -e MIG_ROLE=mig_conocimiento "$imagen_pg" >/dev/null
fi
for _ in $(seq 1 40); do
  podman exec "$pg" pg_isready -U postgres -d conocimiento -h 127.0.0.1 >/dev/null 2>&1 && break
  sleep 1
done
podman exec "$pg" pg_isready -U postgres -d conocimiento -h 127.0.0.1 >/dev/null 2>&1 || { echo "FALLA  pgvector no arrancó"; exit 1; }

if ! podman ps --format '{{.Names}}' | grep -qx "$c10"; then
  podman rm -f "$c10" >/dev/null 2>&1 || true
  podman run -d --name "$c10" --network "$red" --network app --cap-drop all --security-opt no-new-privileges \
    --user 10001 --tmpfs /tmp \
    --secret=jwt_sa02_publica,type=mount,target=/run/secrets/jwt_sa02_publica \
    --secret=pg_conocimiento_svc,type=mount,target=/run/secrets/db_password \
    -e JWT_SA_02_PUBLICA_FILE=/run/secrets/jwt_sa02_publica \
    -e DB_PASSWORD_FILE=/run/secrets/db_password -e DB_HOST="$pg" -e DB_NAME=conocimiento -e DB_USER=svc_conocimiento \
    "$imagen_c10" >/dev/null
fi
for _ in $(seq 1 30); do
  podman exec "$c10" python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/v1/salud',timeout=2)" >/dev/null 2>&1 && break
  sleep 1
done
podman exec "$c10" python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/v1/salud',timeout=2)" >/dev/null 2>&1 || { echo "FALLA  ms-conocimiento no arrancó"; exit 1; }

token(){
  # Firma con la privada REAL del secreto de Podman; el servicio verifica con la pública real.
  podman run --rm --secret=jwt_sa02_privada,type=mount,target=/run/secrets/priv \
    "$imagen_c10" python -c '
import sys, time, jwt
from cryptography.hazmat.primitives import serialization
clave = serialization.load_pem_private_key(open("/run/secrets/priv","rb").read(), password=None)
print(jwt.encode({"sub":"SA-02","scope":sys.argv[1],"pyme":1,"exp":int(time.time())+300},
                 clave, algorithm="EdDSA", headers={"kid":"SA-02"}))
' "$1"
}
editar=$(token conocimiento:editar); leer=$(token conocimiento:leer)
url=http://127.0.0.1:8000

# La imagen expone el puerto solo dentro de la red: se consulta desde el propio contenedor.
ejecutar(){
  podman exec -i -e TOK="$1" -e METODO="$2" -e RUTA="$3" -e CUERPO="$4" "$c10" python - <<'PY'
import json, os, urllib.request
cuerpo = os.environ["CUERPO"].encode() if os.environ["CUERPO"] else None
req = urllib.request.Request("http://127.0.0.1:8000" + os.environ["RUTA"], data=cuerpo, method=os.environ["METODO"],
                             headers={"Authorization": "Bearer " + os.environ["TOK"], "Content-Type": "application/json"})
with urllib.request.urlopen(req, timeout=5) as r:
    print(r.read().decode())
PY
}

markdown=$(sed '1,6d' "$raiz/infra/manuales/ejemplo-haas-vf2.md")
cuerpo=$(printf '%s' "$markdown" | python3 -c 'import json,sys; print(json.dumps({"pyme_id":1,"marca":"Haas","modelo":"VF-2","fuente":"Manual Haas VF-2","url":"https://manuales.ejemplo.mx/haas/vf2","hash_contenido":"spike-h1","markdown":sys.stdin.read()}))')
respuesta=$(ejecutar "$editar" POST /v1/manuales "$cuerpo")
id=$(printf '%s' "$respuesta" | python3 -c 'import json,sys; print(json.load(sys.stdin)["id"])')
ejecutar "$editar" POST "/v1/manuales/$id/aprobar" '{"pyme_id":1}' >/dev/null
resultado=$(ejecutar "$leer" POST /v1/buscar '{"marca":"Haas","modelo":"VF-2","consulta":"aceite"}')
echo "$resultado" | grep -Eq '"pagina": ?14' || { echo "FALLA  la búsqueda no devolvió el fragmento aprobado en la página 14: $resultado"; exit 1; }
resultado2=$(ejecutar "$leer" POST /v1/buscar '{"marca":"Haas","modelo":"VF-2","consulta":"guantes"}')
echo "$resultado2" | grep -Eq '"pagina": ?15' || { echo "FALLA  la búsqueda no devolvió el fragmento aprobado en la página 15: $resultado2"; exit 1; }
echo "$resultado" | grep -q '<script>' && { echo "FALLA  el fragmento trae HTML activo"; exit 1; } || true

echo "flujo conocimiento: todo en orden (importado $id, aprobado y recuperado con páginas 14 y 15 en pgvector real)"
