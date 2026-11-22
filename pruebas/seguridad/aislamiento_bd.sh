#!/bin/bash
# Prueba de denegación de la capa de datos (RNF-03, Matriz §6.2). Sale con 1 si algo se permite que no debía.
set -uo pipefail
fallos=0
espera_error(){ local desc="$1"; shift; if "$@" >/dev/null 2>&1; then echo "FALLA  (se permitió): $desc"; fallos=$((fallos+1)); else echo "ok     (denegado):  $desc"; fi; }
espera_ok(){ local desc="$1"; shift; if "$@" >/dev/null 2>&1; then echo "ok     (permitido): $desc"; else echo "FALLA  (se denegó):  $desc"; fallos=$((fallos+1)); fi; }
q(){ local ct="$1" rol="$2" sec="$3" db="$4" sql="$5"; podman exec -e PGPASSWORD="$(podman exec "$ct" cat /run/secrets/$sec)" "$ct" psql -v ON_ERROR_STOP=1 -h 127.0.0.1 -U "$rol" -d "$db" -qc "$sql"; }

q postgres-nucleo migraciones_nucleo pg_mig nucleo "create table if not exists _prueba(id serial primary key, x text)"
# DT-68: el rol de telemetría no puede UPDATE/DELETE sobre lecturas ni rechazos (solo inserción).
espera_error "svc_telemetria UPDATE lectura"        q postgres-telemetria svc_telemetria pg_svc telemetria "update lectura set valores='{}' where false"
espera_error "svc_telemetria DELETE lectura"        q postgres-telemetria svc_telemetria pg_svc telemetria "delete from lectura where false"
espera_error "svc_telemetria UPDATE rechazo"        q postgres-telemetria svc_telemetria pg_svc telemetria "update rechazo set motivo='x' where false"
espera_error "svc_telemetria DELETE rechazo"        q postgres-telemetria svc_telemetria pg_svc telemetria "delete from rechazo where false"
espera_ok    "svc_django INSERT/UPDATE en su esquema"        q postgres-nucleo svc_django pg_svc nucleo "insert into _prueba(x) values('a'); update _prueba set x='b'"
espera_error "svc_django DELETE"                              q postgres-nucleo svc_django pg_svc nucleo "delete from _prueba"
espera_error "svc_django CREATE TABLE"                        q postgres-nucleo svc_django pg_svc nucleo "create table z(i int)"
espera_error "svc_django DROP TABLE"                          q postgres-nucleo svc_django pg_svc nucleo "drop table _prueba"
espera_error "svc_django entra a C-08 con sus credenciales"   podman exec -e PGPASSWORD="$(podman exec postgres-nucleo cat /run/secrets/pg_svc)" postgres-telemetria psql -h 127.0.0.1 -U svc_django -d telemetria -c "select 1"
espera_error "svc_telemetria entra a C-07 con sus credenciales" podman exec -e PGPASSWORD="$(podman exec postgres-telemetria cat /run/secrets/pg_svc)" postgres-nucleo psql -h 127.0.0.1 -U svc_telemetria -d nucleo -c "select 1"
espera_error "svc_telemetria en la base de otro dominio (postgres)" q postgres-telemetria svc_telemetria pg_svc postgres "select 1"
q postgres-nucleo migraciones_nucleo pg_mig nucleo "drop table _prueba"

# --- Bitácora de solo inserción en C-07 (P-S08), si ya se migró C-03
if podman exec postgres-nucleo psql -U postgres -d nucleo -Atc "select to_regclass('nucleo.bitacora_entrada')" | grep -q bitacora; then
  q postgres-nucleo migraciones_nucleo pg_mig nucleo "insert into pymes_pyme(nombre,limite_monto) values('_p_s08',1) on conflict do nothing"
  espera_ok    "svc_django INSERT en la bitácora" q postgres-nucleo svc_django pg_svc nucleo "insert into bitacora_entrada(pyme_id,actor_tipo,cuenta_servicio,accion,traza_id,creado,referencia) select id,'agente','SA-02','_p_s08','t',now(),'' from pymes_pyme where nombre='_p_s08'"
  espera_error "svc_django UPDATE en la bitácora"   q postgres-nucleo svc_django pg_svc nucleo "update bitacora_entrada set accion='x'"
  espera_error "svc_django DELETE en la bitácora"   q postgres-nucleo svc_django pg_svc nucleo "delete from bitacora_entrada"
  espera_error "svc_django TRUNCATE en la bitácora" q postgres-nucleo svc_django pg_svc nucleo "truncate bitacora_entrada"
  espera_error "dueño (migraciones) UPDATE: lo frena el disparador" q postgres-nucleo migraciones_nucleo pg_mig nucleo "update bitacora_entrada set accion='x'"
  espera_error "dueño (migraciones) DELETE: lo frena el disparador" q postgres-nucleo migraciones_nucleo pg_mig nucleo "delete from bitacora_entrada"
fi
[ "$fallos" -eq 0 ] && echo "AISLAMIENTO: todo en orden" || { echo "AISLAMIENTO: $fallos fallo(s)"; exit 1; }
