#!/bin/bash
# Crea la base, el esquema y los roles de UN servicio (Matriz §6.2, último párrafo).
#  - SVC_ROLE: usuario del servicio. SELECT, INSERT y UPDATE sobre su esquema; nada más.
#  - MIG_ROLE: usuario de migraciones. Dueño del esquema; no corre en producción.
set -euo pipefail
: "${DB_NAME:?}" "${SVC_ROLE:?}" "${MIG_ROLE:?}"

psql -v ON_ERROR_STOP=1 --username postgres --dbname postgres \
  -v db="$DB_NAME" -v svc="$SVC_ROLE" -v mig="$MIG_ROLE" <<'SQL'
-- DT-69: las contraseñas las lee el propio psql de los secretos; así no aparecen en los argumentos del proceso (visibles en /proc).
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
SQL
