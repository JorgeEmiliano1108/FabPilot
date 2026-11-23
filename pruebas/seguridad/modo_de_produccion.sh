#!/bin/bash
# Las unidades de producción no activan los adaptadores de memoria ni la bandera de desarrollo (DT-29; A02:2025, A10:2025).
# Los servicios solo arrancan con PERSISTENCIA=memoria o ADAPTADORES=memoria si además llevan MODO=desarrollo (PL-10). Esta prueba
# lee los Quadlet y falla si alguno pone cualquiera de las dos cosas: una unidad de producción nunca debe poder arrancar en memoria.
# También exige `Tmpfs=/run/secrets` en toda unidad que monte un secreto: con la raíz de solo lectura, podman 6.2 y crun 1.31 no
# crean el punto de montaje del secreto y el contenedor no arranca (fallo del 2026-11-19).
# Las líneas de comentario no cuentan. No necesita Podman. QUADLET_DIR existe solo para probar que la prueba detecta errores.
# Uso: pruebas/seguridad/modo_de_produccion.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"; dir="${QUADLET_DIR:-$raiz/infra/quadlet}"
fallos=0; source "$raiz/pruebas/lib/comun.sh"
[ -d "$dir" ] || { echo "FALLA  no existe $dir"; exit 1; }
# S-5 / DT-46: la red `borde` es interna (sin egreso a internet).
if [ -f "$dir/borde.network" ] && grep -q '^Internal=false' "$dir/borde.network"; then
  mal "borde: Internal=false permite salida a internet"
else ok "borde: red interna (sin salida a internet)"; fi
unidades=$(cd "$dir" && ls ./*.container 2>/dev/null | sed 's|^\./||; s|\.container$||')
[ -n "$unidades" ] || { echo "FALLA  no hay unidades .container en $dir"; exit 1; }
for u in $unidades; do
  f="$dir/$u.container"; activo=$(grep -vE '^[[:space:]]*#' "$f")
  malas=$(echo "$activo" | grep -E '^Environment=("?)(MODO=desarrollo|(PERSISTENCIA|ADAPTADORES)=memoria)' | sed 's/^Environment=//' | tr '\n' ' ')
  if [ -n "$malas" ]; then mal "$u: activa $malas"; else ok "$u: sin memoria ni MODO=desarrollo"; fi
  # También por archivo de entorno: una unidad no debe cargar variables de un archivo que esta prueba no puede leer.
  if echo "$activo" | grep -qE '^EnvironmentFile='; then mal "$u: usa EnvironmentFile=; las variables deben estar en la unidad para poder comprobarlas"; fi
  # DT-69b: las contraseñas de roles no van en argv de psql (visibles en /proc).
  # DT-08: mientras la red `app` va en HTTP (D-35), ningún servicio publica puertos en el host.
  if [ "$u" != "proxy" ] && echo "$activo" | grep -qE '^PublishPort=|^Port='; then
    mal "$u: publica un puerto (DT-08 mitigación de red rota)"
  fi
  # S-5 / DT-11: ninguna unidad de producción acepta CUALQUIER certificado TLS.
  if echo "$activo" | grep -q -- '--inseguro-dev'; then mal "$u: usa --inseguro-dev"; fi
  # S-5 / DT-46: la red `borde` no sale a internet (el simulador y el proxy no necesitan egreso).
  # DT-10: límites de recursos declarados (defensa contra DoS) y arranque acotado.
  faltan=""
  for clave in MemoryMax PidsLimit TimeoutStartSec; do
    echo "$activo" | grep -qE "^$clave=" || faltan="$faltan $clave"
  done
  # S-2/S-3: con SECURE_SSL_REDIRECT el healthcheck debe enviar X-Forwarded-Proto como C-02.
  if [ "$u" = "django" ] && ! echo "$activo" | grep -q 'X-Forwarded-Proto'; then
    mal "django: healthcheck sin X-Forwarded-Proto (daría 301 con SECURE_SSL_REDIRECT)"
  fi
  if [ -z "$faltan" ]; then ok "$u: MemoryMax, PidsLimit y TimeoutStartSec declarados"
  else mal "$u: faltan límites:$faltan"; fi
  # Un secreto montado como archivo necesita un tmpfs escribible en su directorio cuando la raíz es de solo lectura.
  # DT-66: todo secreto con material sensible (TLS, Django, BD) se monta solo para el usuario del contenedor.
  uid_unidad=$(echo "$activo" | sed -n 's/^User=//p')
  for sensible in tls_key django_secret_key django_signing_key pg_nucleo_super pg_nucleo_svc pg_nucleo_mig pg_telemetria_super pg_telemetria_svc pg_telemetria_mig; do
    linea=$(echo "$activo" | grep "^Secret=$sensible," || true)
    if [ -n "$linea" ] && ! echo "$linea" | grep -q "uid=${uid_unidad},mode=0400"; then
      mal "$u: $sensible sin uid=${uid_unidad},mode=0400"
    fi
  done
  if echo "$activo" | grep -q '^Secret='; then
    if echo "$activo" | grep -qE '^Tmpfs=/run/secrets(,|$)'; then
      ok "$u: secretos sobre Tmpfs=/run/secrets"
    else
      mal "$u: monta secretos sin Tmpfs=/run/secrets (raíz de solo lectura)"
    fi
  fi
done

# Los scripts que lanzan un contenedor de un solo uso con `--read-only` y secretos tienen la misma restricción.
scripts="${SCRIPTS_DIR:-$raiz/infra/scripts}"
for f in "$scripts"/*.sh; do
  [ -f "$f" ] || continue
  activo=$(grep -vE '^[[:space:]]*#' "$f")
  if echo "$activo" | grep -q -- '--secret' && echo "$activo" | grep -q -- '--read-only'; then
    if echo "$activo" | grep -q -- '--tmpfs /run/secrets'; then
      ok "$(basename "$f"): secretos sobre --tmpfs /run/secrets"
    else
      mal "$(basename "$f"): secretos sin --tmpfs /run/secrets (raíz de solo lectura)"
    fi
  fi
done
# DT-69b: el script de roles no pasa contraseñas en argv de psql (visibles en /proc).
roles="$raiz/infra/postgres/init-servicio.sh"
if grep -qE -- '-v +[a-z_]*pw=' "$roles"; then
  mal "init-servicio.sh pasa contraseñas en argv de psql"
else ok "init-servicio.sh sin contraseñas en argv"; fi

if [ "$fallos" -eq 0 ]; then echo "modo de producción: todo en orden"; else echo "modo de producción: $fallos fallo(s)"; exit 1; fi
