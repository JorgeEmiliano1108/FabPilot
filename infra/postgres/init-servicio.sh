#!/bin/bash
# Crea la base, el esquema y los roles de UN servicio (Matriz §6.2, último párrafo).
#  - SVC_ROLE: usuario del servicio. SELECT, INSERT y UPDATE sobre su esquema; nada más.
#  - MIG_ROLE: usuario de migraciones. Dueño del esquema; no corre en producción.
#  - DT-68: en telemetria, lectura y rechazo son de solo inserción (sin UPDATE).
set -euo pipefail
: "${DB_NAME:?}" "${SVC_ROLE:?}" "${MIG_ROLE:?}"

psql -v ON_ERROR_STOP=1 --username postgres --dbname postgres \
  -v db="$DB_NAME" -v svc="$SVC_ROLE" -v mig="$MIG_ROLE" <<'SQL'
-- DT-69: la contraseña se lee AQUÍ (dentro de psql), nunca en argv donde la vería /proc.
\set svc_pw `cat /run/secrets/pg_svc`
\set mig_pw `cat /run/secrets/pg_mig`
CREATE ROLE :"svc" LOGIN PASSWORD :'svc_pw' NOSUPERUSER NOCREATEDB NOCREATEROLE;
CREATE ROLE :"mig" LOGIN PASSWORD :'mig_pw' NOSUPERUSER NOCREATEDB NOCREATEROLE;
CREATE DATABASE :"db" OWNER :"mig";
REVOKE ALL ON DATABASE :"db" FROM PUBLIC;
GRANT CONNECT ON DATABASE :"db" TO :"svc";
-- Privilegio mínimo: ningún rol de servicio entra a las bases por defecto.
REVOKE CONNECT ON DATABASE postgres FROM PUBLIC;
REVOKE CONNECT ON DATABASE template1 FROM PUBLIC;
SQL

psql -v ON_ERROR_STOP=1 --username postgres --dbname "$DB_NAME" \
  -v svc="$SVC_ROLE" -v mig="$MIG_ROLE" -v esq="$DB_NAME" <<'SQL'
REVOKE ALL ON SCHEMA public FROM PUBLIC;
CREATE SCHEMA :"esq" AUTHORIZATION :"mig";
GRANT USAGE ON SCHEMA :"esq" TO :"svc";
ALTER ROLE :"svc" SET search_path = :"esq";
ALTER ROLE :"mig" SET search_path = :"esq";
ALTER DEFAULT PRIVILEGES FOR ROLE :"mig" IN SCHEMA :"esq"
  GRANT SELECT, INSERT, UPDATE ON TABLES TO :"svc";
ALTER DEFAULT PRIVILEGES FOR ROLE :"mig" IN SCHEMA :"esq"
  GRANT USAGE, SELECT, UPDATE ON SEQUENCES TO :"svc";
-- DT-68: lecturas y rechazos son de SOLO INSERCIÓN. El esquema de telemetría no admite UPDATE sobre ellas;
-- se ejecuta después de los grants (las tablas ya existen porque las crean las migraciones previas).
DO $$ BEGIN
  IF :'esq' = 'telemetria' THEN
    IF to_regclass('telemetria.lectura') IS NOT NULL THEN REVOKE UPDATE ON telemetria.lectura FROM :"svc"; END IF;
    IF to_regclass('telemetria.rechazo') IS NOT NULL THEN REVOKE UPDATE ON telemetria.rechazo FROM :"svc"; END IF;
  END IF;
END $$;
SQL
