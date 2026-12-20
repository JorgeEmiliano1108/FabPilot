#!/bin/bash
# F2.1 · Verifica la base vectorial local (ADR 0044) sin tocar la pila: red, contenedor e imagen
# desechables con etiqueta :base-vectorial. Comprueba extensión, índice HNSW, dimensión del vector
# y que el filtro por PYME y aprobado excluye lo demás. No imprime secretos.
set -euo pipefail
raiz="$(cd "$(dirname "$0")/.." && pwd)"; red=fabpilot-prueba-vectorial; nombre=prueba-vectorial; datos=/tmp/opencode/pgdata-vectorial
imagen=docker.io/pgvector/pgvector:pg18@sha256:38681dc6eaf55308e2a4c6de392d131652dcfac70e1263e35cd9b5ea3fe39782

for s in pg_conocimiento_super pg_conocimiento_svc pg_conocimiento_mig; do
  if ! podman secret exists "$s" 2>/dev/null; then
    head -c 33 /dev/urandom | base64 | tr -d '\n=+/' | podman secret create "$s" - >/dev/null
    echo "secreto de prueba creado: $s"
  fi
done

limpiar(){ podman rm -f "$nombre" >/dev/null 2>&1 || true; podman network rm "$red" >/dev/null 2>&1 || true; podman unshare rm -rf "$datos"; }
trap limpiar EXIT; limpiar
podman network create --internal "$red" >/dev/null
rm -rf "$datos"; mkdir -p "$datos"; podman unshare chown 70:70 "$datos"
# Nota: este crun no puede abrir varios secretos montados con --read-only (mismo hallazgo que
# en falsificacion_jwt.sh); la imagen de producción sí corre ReadOnly=true en el quadlet.
podman run -d --name "$nombre" --network "$red" --user 70 --cap-drop all \
  --security-opt no-new-privileges --tmpfs /tmp --tmpfs /run/postgresql \
  -v "$datos:/var/lib/postgresql:z" \
  -v "$raiz/infra/postgres/init-servicio.sh:/docker-entrypoint-initdb.d/10-init-servicio.sh:ro,z" \
  -v "$raiz/infra/postgres/20-conocimiento.sh:/docker-entrypoint-initdb.d/20-conocimiento.sh:ro,z" \
  --secret=pg_conocimiento_super,type=mount,target=/run/secrets/pg_super \
  --secret=pg_conocimiento_svc,type=mount,target=/run/secrets/pg_svc \
  --secret=pg_conocimiento_mig,type=mount,target=/run/secrets/pg_mig \
  -e POSTGRES_PASSWORD_FILE=/run/secrets/pg_super -e DB_NAME=conocimiento \
  -e SVC_ROLE=svc_conocimiento -e MIG_ROLE=mig_conocimiento \
  "$imagen" >/dev/null

for _ in $(seq 1 40); do
  podman exec "$nombre" pg_isready -U postgres -d conocimiento -h 127.0.0.1 >/dev/null 2>&1 && break
  sleep 1
done
podman exec "$nombre" pg_isready -U postgres -d conocimiento -h 127.0.0.1 >/dev/null 2>&1 || { echo "FALLA  la base no arrancó"; exit 1; }

sql(){ podman exec "$nombre" psql -U postgres -d conocimiento -v ON_ERROR_STOP=1 -Atc "$1"; }

[ "$(sql "SELECT count(*) FROM pg_extension WHERE extname='vector'")" = "1" ] || { echo "FALLA  sin extensión vector"; exit 1; }
[ "$(sql "SELECT count(*) FROM pg_indexes WHERE indexname='fragmento_vector_idx' AND indexdef LIKE '%hnsw%'")" = "1" ] || { echo "FALLA  sin índice HNSW"; exit 1; }

sql "INSERT INTO conocimiento.documento_de_conocimiento (id, pyme_id, marca, modelo, fuente, url, hash_contenido, aprobado)
     VALUES (11, 1, 'Haas', 'VF-2', 'Manual Haas', 'https://ejemplo.mx/11', 'h1', true),
            (12, 2, 'Haas', 'VF-2', 'Manual Haas', 'https://ejemplo.mx/12', 'h2', true),
            (13, 1, 'Haas', 'VF-2', 'Manual Haas', 'https://ejemplo.mx/13', 'h3', false);
     INSERT INTO conocimiento.fragmento_de_conocimiento (pyme_id, documento_id, marca, modelo, pagina, texto, embedding, hash_contenido, aprobado)
     SELECT 1, 11, 'Haas', 'VF-2', 14, 'Cambiar aceite cada 500 h', ARRAY(SELECT 0.1::float4 FROM generate_series(1,1024))::vector, 'h1', true;
     INSERT INTO conocimiento.fragmento_de_conocimiento (pyme_id, documento_id, marca, modelo, pagina, texto, embedding, hash_contenido, aprobado)
     SELECT 2, 12, 'Haas', 'VF-2', 9, 'Otra PYME', ARRAY(SELECT 0.1::float4 FROM generate_series(1,1024))::vector, 'h2', true;
     INSERT INTO conocimiento.fragmento_de_conocimiento (pyme_id, documento_id, marca, modelo, pagina, texto, embedding, hash_contenido, aprobado)
     SELECT 1, 13, 'Haas', 'VF-2', 3, 'Sin aprobar', ARRAY(SELECT 0.1::float4 FROM generate_series(1,1024))::vector, 'h3', false;" >/dev/null

resultado=$(sql "SELECT documento_id FROM conocimiento.fragmento_de_conocimiento
  WHERE pyme_id=1 AND marca='Haas' AND modelo='VF-2' AND aprobado
  ORDER BY embedding <=> (ARRAY(SELECT 0.1::float4 FROM generate_series(1,1024))::vector) LIMIT 1;")
[ "$resultado" = "11" ] || { echo "FALLA  filtro por PYME y aprobado: $resultado"; exit 1; }

 textual=$(sql "SELECT documento_id FROM conocimiento.fragmento_de_conocimiento f
  JOIN conocimiento.documento_de_conocimiento d ON d.id=f.documento_id
  WHERE f.pyme_id=1 AND f.marca='Haas' AND f.modelo='VF-2' AND f.aprobado AND d.aprobado
  AND to_tsvector('spanish', f.texto) @@ plainto_tsquery('spanish', 'aceite') LIMIT 1;")
[ "$textual" = "11" ] || { echo "FALLA  búsqueda textual: $textual"; exit 1; }

# DT-93: a lo sumo un documento aprobado por (PYME, marca, modelo). El 11 ya está aprobado; un segundo aprobado de la misma máquina debe chocar,
# y aprobar otro modelo, otra PYME o un documento sin aprobar no.
if sql "INSERT INTO conocimiento.documento_de_conocimiento (pyme_id, marca, modelo, hash_contenido, aprobado) VALUES (1, 'Haas', 'VF-2', 'dup', true)" >/dev/null 2>&1; then
  echo "FALLA  dos documentos aprobados de la misma máquina (DT-93)"; exit 1; fi
sql "INSERT INTO conocimiento.documento_de_conocimiento (pyme_id, marca, modelo, hash_contenido, aprobado) VALUES (1, 'Haas', 'VF-3', 'otro-modelo', true), (1, 'Haas', 'VF-2', 'borrador', false)" >/dev/null \
  || { echo "FALLA  el índice único bloquea casos legítimos (otro modelo o sin aprobar)"; exit 1; }

echo "base vectorial: todo en orden (extensión, HNSW, 1024 dimensiones, textual, aislamiento por PYME y una versión aprobada por máquina)"
