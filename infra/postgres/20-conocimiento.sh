#!/bin/bash
# ADR 0044: la extensión vectorial y el índice HNSW se crean en la base del conocimiento.
# Se ejecuta DESPUÉS de 10-init-servicio.sh, que ya creó los roles y el esquema.
set -euo pipefail
: "${DB_NAME:?}" "${SVC_ROLE:?}" "${MIG_ROLE:?}"

psql -v ON_ERROR_STOP=1 --username postgres --dbname "$DB_NAME" \
  -v svc="$SVC_ROLE" -v mig="$MIG_ROLE" -v esq="$DB_NAME" <<'SQL'
CREATE EXTENSION IF NOT EXISTS vector;
GRANT USAGE ON SCHEMA public TO :"mig";
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO :"svc";
SQL

psql -v ON_ERROR_STOP=1 --username postgres --dbname "$DB_NAME" \
  -v svc="$SVC_ROLE" -v esq="$DB_NAME" <<'SQL'
CREATE TABLE IF NOT EXISTS :"esq".documento_de_conocimiento (
    id bigserial PRIMARY KEY,
    pyme_id integer NOT NULL,
    marca text NOT NULL DEFAULT '',
    modelo text NOT NULL DEFAULT '',
    fuente text NOT NULL DEFAULT '',
    url text NOT NULL DEFAULT '',
    fecha_verificacion date,
    hash_contenido text NOT NULL DEFAULT '',
    markdown text NOT NULL DEFAULT '',
    aprobado boolean NOT NULL DEFAULT false,
    activo boolean NOT NULL DEFAULT true
);
CREATE TABLE IF NOT EXISTS :"esq".fragmento_de_conocimiento (
    id bigserial PRIMARY KEY,
    pyme_id integer NOT NULL,
    documento_id integer NOT NULL REFERENCES :"esq".documento_de_conocimiento(id),
    marca text NOT NULL DEFAULT '',
    modelo text NOT NULL DEFAULT '',
    pagina integer NOT NULL DEFAULT 0,
    texto text NOT NULL,
    embedding vector(1024),
    hash_contenido text NOT NULL DEFAULT '',
    aprobado boolean NOT NULL DEFAULT false
);
CREATE INDEX IF NOT EXISTS fragmento_vector_idx ON :"esq".fragmento_de_conocimiento
  USING hnsw (embedding vector_cosine_ops) WHERE aprobado;
-- DT-93: una sola versión aprobada por máquina, también entre dos aprobaciones concurrentes de documentos distintos.
CREATE UNIQUE INDEX IF NOT EXISTS documento_una_aprobada_idx ON :"esq".documento_de_conocimiento (pyme_id, marca, modelo) WHERE aprobado;
CREATE INDEX IF NOT EXISTS fragmento_pyme_idx ON :"esq".fragmento_de_conocimiento (pyme_id, marca, modelo, aprobado);
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA :"esq" TO :"svc";
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA :"esq" TO :"svc";
SQL
