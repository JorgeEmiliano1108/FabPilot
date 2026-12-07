#!/bin/bash
# Las unidades de producción no activan los adaptadores de memoria ni la bandera de desarrollo (DT-29; A02:2025, A10:2025).
# Los servicios solo arrancan con PERSISTENCIA=memoria o ADAPTADORES=memoria si además llevan MODO=desarrollo (PL-10). Esta prueba
# lee los Quadlet y falla si alguno pone cualquiera de las dos cosas: una unidad de producción nunca debe poder arrancar en memoria.
# Las líneas de comentario no cuentan. No necesita Podman. QUADLET_DIR existe solo para probar que la prueba detecta errores.
# Uso: pruebas/seguridad/modo_de_produccion.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"; dir="${QUADLET_DIR:-$raiz/infra/quadlet}"
fallos=0; ok(){ echo "OK     $1"; }; mal(){ echo "FALLA  $1"; fallos=$((fallos + 1)); }
[ -d "$dir" ] || { echo "FALLA  no existe $dir"; exit 1; }
unidades=$(cd "$dir" && ls ./*.container 2>/dev/null | sed 's|^\./||; s|\.container$||')
[ -n "$unidades" ] || { echo "FALLA  no hay unidades .container en $dir"; exit 1; }
for u in $unidades; do
  f="$dir/$u.container"; activo=$(grep -vE '^[[:space:]]*#' "$f")
  malas=$(echo "$activo" | grep -E '^Environment=("?)(MODO=desarrollo|(PERSISTENCIA|ADAPTADORES)=memoria)' | sed 's/^Environment=//' | tr '\n' ' ')
  if [ -n "$malas" ]; then mal "$u: activa $malas"; else ok "$u: sin memoria ni MODO=desarrollo"; fi
  # DT-46: la red `borde` no sale a internet (simulador y proxy solo hablan con redes internas).
if [ -f "$dir/borde.network" ] && grep -q '^Internal=false' "$dir/borde.network"; then
  mal "borde: Internal=false permite salida a internet"
else ok "borde: red interna (sin salida a internet)"; fi
# DT-11: el simulador verifica el certificado del proxy; nunca acepta cualquiera.
sim="$dir/simulador.container"
if [ -f "$sim" ]; then
  if grep -q -- '--inseguro-dev' "$sim"; then mal "simulador: sigue con --inseguro-dev"; else ok "simulador: sin bandera de desarrollo"; fi
  if grep -q -- '--ca /run/secrets/tls.crt' "$sim" && grep -q 'Secret=tls_cert' "$sim"; then
    ok "simulador: verifica el certificado del proxy"
  else mal "simulador: no monta ni usa la CA del proxy"; fi
else mal "falta simulador.container"; fi
# El SAN del certificado debe incluir el host `proxy` que usa el simulador.
if grep -q 'DNS:proxy' "$raiz/infra/scripts/certificados.sh"; then ok "el certificado del proxy incluye DNS:proxy"; else mal "el certificado no sirve para https://proxy:8443"; fi

# También por archivo de entorno: una unidad no debe cargar variables de un archivo que esta prueba no puede leer.
  if echo "$activo" | grep -qE '^EnvironmentFile='; then mal "$u: usa EnvironmentFile=; las variables deben estar en la unidad para poder comprobarlas"; fi
  # WP-01b/S2: con la raíz de solo lectura, podman 6.2 y crun 1.31 no crean el punto de montaje
  # del secreto. Sin este tmpfs el contenedor no arranca (fallo del 2026-11-19).
  if echo "$activo" | grep -q '^Secret='; then
    if echo "$activo" | grep -qE '^Tmpfs=/run/secrets(,|$)'; then
      ok "$u: secretos sobre Tmpfs=/run/secrets"
    else
      mal "$u: monta secretos sin Tmpfs=/run/secrets (raíz de solo lectura)"
    fi
  fi
done

# Los scripts one-shot con `--read-only` y secretos tienen la misma restricción.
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
if [ "$fallos" -eq 0 ]; then echo "modo de producción: todo en orden"; else echo "modo de producción: $fallos fallo(s)"; exit 1; fi
