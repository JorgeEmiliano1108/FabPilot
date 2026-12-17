#!/bin/bash
# Crea los Podman secrets (RNF-09). Idempotente: no reemplaza uno que ya existe.
# Incluye los pares Ed25519 de las cuentas de servicio (jwt_saXX_privada y jwt_saXX_publica).
# Los valores se generan al azar y nunca pasan por un archivo del repositorio.
set -euo pipefail
crear(){ podman secret exists "$1" 2>/dev/null && { echo "ya existe: $1"; return; }
         head -c 33 /dev/urandom | base64 | tr -d '\n=+/' | podman secret create "$1" - >/dev/null && echo "creado: $1"; }
for n in pg_nucleo_super pg_nucleo_svc pg_nucleo_mig pg_telemetria_super pg_telemetria_svc pg_telemetria_mig pg_conocimiento_super pg_conocimiento_svc pg_conocimiento_mig pg_riesgo_super pg_riesgo_svc pg_riesgo_mig lote_clave django_secret_key django_signing_key; do crear "$n"; done

# Pares de claves Ed25519 de las cuentas de servicio que firman (ADR 0006 v2, D-13; hallazgo A-1). La privada y la pública se crean
# juntas en un directorio temporal privado y nunca pasan por un archivo del repositorio ni por la salida. No se regeneran si ya
# existen (rotar un par es un acto explícito: borrar los dos secretos y volver a ejecutar) y un par a medias es un error, no se completa.
# Las claves HMAC clave_sa0X (HS256) ya no se crean: PL-06 y PL-07 las sustituyeron por estos pares. Los secretos clave_sa0X que
# queden en un equipo ya no los usa ningún contenedor; se borran a mano con `podman secret rm`. CUENTAS_JWT existe solo para probar los errores.
par_ed25519(){
  local priv="jwt_$1_privada" pub="jwt_$1_publica" hay_priv=0 hay_pub=0
  podman secret exists "$priv" 2>/dev/null && hay_priv=1
  podman secret exists "$pub" 2>/dev/null && hay_pub=1
  if [ "$hay_priv$hay_pub" = 11 ]; then echo "ya existe: $priv, $pub"; return 0; fi
  if [ "$hay_priv" != "$hay_pub" ]; then
    echo "ERROR: par incompleto de $1 ($priv=$hay_priv, $pub=$hay_pub); borra el que quede y vuelve a ejecutar" >&2; return 1
  fi
  (
    umask 077; d=$(mktemp -d); trap 'rm -rf "$d"' EXIT
    openssl genpkey -algorithm ED25519 -out "$d/k" 2>/dev/null && openssl pkey -in "$d/k" -pubout -out "$d/p" 2>/dev/null \
      && podman secret create "$priv" "$d/k" >/dev/null && podman secret create "$pub" "$d/p" >/dev/null
  ) || { podman secret rm "$priv" "$pub" >/dev/null 2>&1 || true; echo "ERROR: no se pudo crear el par de $1" >&2; return 1; }
  echo "creado: $priv, $pub"
}
for c in ${CUENTAS_JWT:-sa01 sa02 sa03 sa06}; do par_ed25519 "$c"; done

# API key de NVIDIA NIM (ADR 0028): NO se genera al azar; la entrega el responsable por variable de entorno
# o stdin, nunca por un archivo del repositorio. El valor no se imprime ni se guarda en claro.
if ! podman secret exists nim_api_key 2>/dev/null; then
  if [ -n "${NIM_API_KEY:-}" ]; then
    printf '%s' "$NIM_API_KEY" | podman secret create nim_api_key - >/dev/null
    echo "creado: nim_api_key (desde NIM_API_KEY; valor no mostrado)"
  elif [ -t 0 ]; then
    echo "Introduce la API key de NIM (no se mostrará):" >&2
    read -rs clave_nim
    printf '%s' "$clave_nim" | podman secret create nim_api_key - >/dev/null
    unset clave_nim
    echo "creado: nim_api_key (valor no mostrado)"
  else
    echo "FALTA: NIM_API_KEY o entrada interactiva. Crea el secreto antes de arrancar ms-agentes." >&2
    exit 1
  fi
fi

# Stripe (pago de prueba, ADR 0016): los valores salen del panel de Stripe, nunca se generan al azar ni se imprimen.
# Son opcionales: sin ellos el pago queda deshabilitado (STRIPE_SANDBOX_HABILITADO=false) y el webhook falla cerrado.
entrada(){
  podman secret exists "$1" 2>/dev/null && { echo "ya existe: $1"; return 0; }
  local valor="${!2:-}"
  if [ -z "$valor" ] && [ -t 0 ]; then echo "Introduce $1 (no se mostrará):" >&2; read -rs valor; fi
  if [ -z "$valor" ]; then echo "AVISO: falta $1 (exporta $2 o ejecuta interactivo); el pago quedará deshabilitado" >&2; return 1; fi
  printf '%s' "$valor" | podman secret create "$1" - >/dev/null && echo "creado: $1 (valor no mostrado)"
}
entrada stripe_clave_secreta STRIPE_CLAVE_SECRETA || true
entrada stripe_secreto_webhook STRIPE_SECRETO_WEBHOOK || true

# TLS: CA local + certificado con SAN del host. Zero trust: la app fía solo en esta CA.
"$(dirname "$0")/certificados.sh"
