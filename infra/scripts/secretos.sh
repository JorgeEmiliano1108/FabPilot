#!/bin/bash
# Crea los Podman secrets (RNF-09). Idempotente: no reemplaza uno que ya existe.
# Los valores se generan al azar y nunca pasan por un archivo del repositorio.
set -euo pipefail
crear(){ podman secret exists "$1" 2>/dev/null && { echo "ya existe: $1"; return; }
         head -c 33 /dev/urandom | base64 | tr -d '\n=+/' | podman secret create "$1" - >/dev/null && echo "creado: $1"; }
for n in pg_nucleo_super pg_nucleo_svc pg_nucleo_mig pg_telemetria_super pg_telemetria_svc pg_telemetria_mig django_secret_key clave_sa01 clave_sa02 clave_sa03; do crear "$n"; done

# Certificado TLS autofirmado SOLO para desarrollo (Supuesto: sin dominio real definido).
if ! podman secret exists tls_cert 2>/dev/null; then
  d=$(mktemp -d); trap 'rm -rf "$d"' EXIT
  openssl req -x509 -newkey rsa:3072 -nodes -days 90 -subj "/CN=localhost" \
    -addext "subjectAltName=DNS:localhost,IP:127.0.0.1" -keyout "$d/k" -out "$d/c" 2>/dev/null
  podman secret create tls_cert "$d/c" >/dev/null && podman secret create tls_key "$d/k" >/dev/null
  echo "creado: tls_cert, tls_key"
fi
