#!/bin/bash
# CA local + certificado del proxy para la demo en esta máquina.
# Zero trust: el móvil confía SOLO en esta CA; HTTPS obligatorio; sin IP quemada en Dart.
# Uso: FABPILOT_HOST=10.42.0.1 infra/scripts/certificados.sh
# La llave de la CA nunca sale de Podman secrets. El cert público se copia a la app.
set -euo pipefail

raiz=$(cd "$(dirname "$0")/../.." && pwd)
host=${FABPILOT_HOST:-10.42.0.1}

servicios="django ms-agentes ms-conocimiento ms-ingesta ms-prediccion ms-telemetria"
if podman secret exists tls_cert 2>/dev/null && podman secret exists tls_django_cert 2>/dev/null \
   && [ "${FABPILOT_FORCE_CERT:-0}" != "1" ]; then
  echo "tls_cert y las hojas de servicio ya existen. No se regeneran. Usa FABPILOT_FORCE_CERT=1 para rotar."
  exit 0
fi

d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT

# CA local
openssl ecparam -name prime256v1 -genkey -noout -out "$d/ca.key" 2>/dev/null
openssl req -x509 -new -key "$d/ca.key" -sha256 -days 3650 -subj "/CN=FabPilot Local CA" \
  -addext "basicConstraints=critical,CA:TRUE" \
  -addext "keyUsage=critical,keyCertSign,cRLSign" -out "$d/ca.crt" 2>/dev/null

# Hoja para el proxy
openssl ecparam -name prime256v1 -genkey -noout -out "$d/tls.key" 2>/dev/null
openssl req -new -key "$d/tls.key" -subj "/CN=fabpilot.local" -out "$d/tls.csr" 2>/dev/null
cat > "$d/tls.ext" <<EOF
basicConstraints=CA:FALSE
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
subjectAltName=DNS:localhost,DNS:fedora.local,DNS:fabpilot.local,DNS:proxy,IP:127.0.0.1,IP:$host
EOF
openssl x509 -req -in "$d/tls.csr" -CA "$d/ca.crt" -CAkey "$d/ca.key" -CAcreateserial \
  -days 825 -sha256 -extfile "$d/tls.ext" -out "$d/tls.crt" 2>/dev/null

# Hoja por servicio (TLS interno, DT-08): cada proceso tiene su propia clave y su SAN con su nombre DNS.
for s in $servicios; do
  openssl ecparam -name prime256v1 -genkey -noout -out "$d/$s.key" 2>/dev/null
  openssl req -new -key "$d/$s.key" -subj "/CN=$s" -out "$d/$s.csr" 2>/dev/null
  cat > "$d/$s.ext" <<EOF
basicConstraints=CA:FALSE
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
subjectAltName=DNS:$s,DNS:localhost,IP:127.0.0.1
EOF
  openssl x509 -req -in "$d/$s.csr" -CA "$d/ca.crt" -CAkey "$d/ca.key" -CAcreateserial \
    -days 825 -sha256 -extfile "$d/$s.ext" -out "$d/$s.crt" 2>/dev/null
done

# Podman secrets: rotación explícita
secretos="tls_cert tls_key fabpilot_ca fabpilot_ca_key"
for s in $servicios; do secretos="$secretos tls_${s}_cert tls_${s}_key"; done
for s in $secretos; do
  podman secret rm "$s" >/dev/null 2>&1 || true
done
podman secret create tls_cert "$d/tls.crt" >/dev/null
podman secret create tls_key "$d/tls.key" >/dev/null
podman secret create fabpilot_ca "$d/ca.crt" >/dev/null
podman secret create fabpilot_ca_key "$d/ca.key" >/dev/null
for s in $servicios; do
  podman secret create "tls_${s}_cert" "$d/$s.crt" >/dev/null
  podman secret create "tls_${s}_key" "$d/$s.key" >/dev/null
done

# CA pública a la app (no es secreto; la llave sí lo es)
dest="$raiz/app/android/app/src/main/res/raw"
mkdir -p "$dest"
cp "$d/ca.crt" "$dest/fabpilot_ca.crt"

echo "CA y certificado creados para host=$host"
openssl x509 -in "$d/tls.crt" -noout -subject -ext subjectAltName | sed -n '1,4p'
