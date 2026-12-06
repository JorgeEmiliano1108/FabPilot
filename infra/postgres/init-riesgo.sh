#!/bin/bash
# Crea la base de riesgo y sus roles (ADR 0055). Igual que init-servicio.sh, pero el rol de
# servicio recibe CREATE en su esquema mientras C-05 no tenga migraciones propias: el adaptador
# crea la tabla `riesgo` de forma idempotente en el primer uso. Cuando lleguen las migraciones,
# quitar este privilegio y pasar la tabla al rol de migraciones.
set -euo pipefail
: "${DB_NAME:?}" "${SVC_ROLE:?}" "${MIG_ROLE:?}"

psql -v ON_ERROR_STOP=1 --username postgres --dbname postgres \
  -v db="$DB_NAME" -v svc="$SVC_ROLE" -v mig="$MIG_ROLE" \
  -v svc_pw="$(cat /run/secrets/pg_svc)" -v mig_pw="$(cat /run/secrets/pg_mig)" <<'SQL'
CREATE ROLE :"svc" LOGIN PASSWORD :'svc_pw' NOSUPERUSER NOCREATEDB NOCREATEROLE;
CREATE ROLE :"mig" LOGIN PASSWORD :'mig_pw' NOSUPERUSER NOCREATEDB NOCREATEROLE;
CREATE DATABASE :"db" OWNER :"mig";
REVOKE ALL ON DATABASE :"db" FROM PUBLIC;
GRANT CONNECT ON DATABASE :"db" TO :"svc";
REVOKE CONNECT ON DATABASE postgres FROM PUBLIC;
REVOKE CONNECT ON DATABASE template1 FROM PUBLIC;
SQL

psql -v ON_ERROR_STOP=1 --username postgres --dbname "$DB_NAME" \
  -v svc="$SVC_ROLE" -v mig="$MIG_ROLE" -v esq="$DB_NAME" <<'SQL'
REVOKE ALL ON SCHEMA public FROM PUBLIC;
CREATE SCHEMA :"esq" AUTHORIZATION :"mig";
GRANT USAGE, CREATE ON SCHEMA :"esq" TO :"svc";
ALTER ROLE :"svc" SET search_path = :"esq";
ALTER ROLE :"mig" SET search_path = :"esq";
ALTER DEFAULT PRIVILEGES FOR ROLE :"mig" IN SCHEMA :"esq"
  GRANT SELECT, INSERT, UPDATE ON TABLES TO :"svc";
SQL
