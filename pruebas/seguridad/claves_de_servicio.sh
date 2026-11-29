#!/bin/bash
# Pares de claves Ed25519 de las cuentas de servicio (ADR 0006 v2, D-13; hallazgo A-1; RNF-09).
# Comprueba que cada cuenta que firma (SA-01, SA-02, SA-03) tiene su par como Podman secrets, que el par es coherente
# (la pública sale de la privada y una firma verifica solo con su pareja) y que no hay claves privadas en el repositorio.
# Nunca imprime material de clave: solo OK o FALLA. Uso: pruebas/seguridad/claves_de_servicio.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
d=$(mktemp -d); umask 077; trap 'rm -rf "$d"' EXIT
fallos=0; ok(){ echo "OK     $1"; }; mal(){ echo "FALLA  $1"; fallos=$((fallos + 1)); }
leer(){ podman secret inspect --showsecret --format '{{.SecretData}}' "$1" 2>/dev/null; }   # solo hacia un archivo o una tubería, nunca a la salida
printf 'mensaje de prueba' > "$d/m"
cuentas=(${CUENTAS_JWT:-sa01 sa02 sa03})   # CUENTAS_JWT existe solo para probar que esta prueba detecta pares mal formados

for c in "${cuentas[@]}"; do
  priv="jwt_${c}_privada"; pub="jwt_${c}_publica"
  if ! podman secret exists "$priv" 2>/dev/null || ! podman secret exists "$pub" 2>/dev/null; then mal "$c: faltan los secretos $priv y $pub"; continue; fi
  leer "$priv" > "$d/$c.k"; leer "$pub" > "$d/$c.p"
  [ "$(head -1 "$d/$c.k")" = "-----BEGIN PRIVATE KEY-----" ] && ok "$c: la privada es una clave PEM privada" || mal "$c: la privada no tiene formato PEM privado"
  [ "$(head -1 "$d/$c.p")" = "-----BEGIN PUBLIC KEY-----" ] && ok "$c: la pública es una clave PEM pública" || mal "$c: la pública no tiene formato PEM público"
  [ -n "$(openssl pkey -in "$d/$c.k" -pubout 2>/dev/null)" ] && [ "$(openssl pkey -in "$d/$c.k" -pubout 2>/dev/null)" = "$(openssl pkey -pubin -in "$d/$c.p" -pubout 2>/dev/null)" ] && ok "$c: la pública corresponde a la privada" || mal "$c: la pública NO corresponde a la privada"
  openssl pkey -in "$d/$c.k" -text -noout 2>/dev/null | grep -qi "ED25519" && ok "$c: es una clave Ed25519" || mal "$c: no es una clave Ed25519"
  if openssl pkeyutl -sign -inkey "$d/$c.k" -rawin -in "$d/m" -out "$d/$c.s" 2>/dev/null && openssl pkeyutl -verify -pubin -inkey "$d/$c.p" -rawin -in "$d/m" -sigfile "$d/$c.s" >/dev/null 2>&1
  then ok "$c: una firma verifica con su pública"; else mal "$c: la firma no verifica con su pública"; fi
done

# Una firma de una cuenta no debe verificar con la pública de otra, y las públicas deben ser distintas.
for a in "${cuentas[@]}"; do for b in "${cuentas[@]}"; do
  [ "$a" = "$b" ] && continue
  [ -s "$d/$a.s" ] && [ -s "$d/$b.p" ] || continue
  if openssl pkeyutl -verify -pubin -inkey "$d/$b.p" -rawin -in "$d/m" -sigfile "$d/$a.s" >/dev/null 2>&1
  then mal "la firma de $a verifica con la pública de $b"; else ok "la firma de $a NO verifica con la pública de $b"; fi
done; done
publicas=$(ls "$d"/*.p 2>/dev/null | wc -l)
if [ "$publicas" -lt "${#cuentas[@]}" ]; then mal "faltan claves públicas para compararlas (hay $publicas de ${#cuentas[@]})"
else
  huellas=$(for f in "$d"/*.p; do openssl pkey -pubin -in "$f" -outform DER 2>/dev/null | sha256sum; done)   # huella de la clave completa, no de sus líneas
  if [ "$(printf '%s\n' "$huellas" | sort | uniq -d | wc -l)" = 0 ]; then ok "las claves públicas son todas distintas"; else mal "hay claves públicas repetidas entre cuentas"; fi
fi

# Ninguna clave privada en los archivos versionados. Se excluyen con motivo:
# - este script contiene el texto del encabezado para comprobar las claves de prueba;
# - el helper de C-05 solo CONSTRUYE el encabezado a partir de un secreto de entorno/archivo,
#   nunca guarda material de clave (verificado en su código: `_limpiar_pem`).
if git -C "$raiz" grep -I -l -e "BEGIN .*PRIVATE KEY" -- . \
  ':!pruebas/seguridad/claves_de_servicio.sh' \
  ':!servicios/ms-prediccion/src/ms_prediccion/adaptadores/salida/claves_de_servicio.py' \
  ':!skills-main' >/dev/null 2>&1
then mal "hay una clave privada en archivos versionados"; else ok "no hay claves privadas en los archivos versionados"; fi

if [ "$fallos" -eq 0 ]; then echo "claves de servicio: todo en orden"; else echo "claves de servicio: $fallos fallo(s)"; exit 1; fi
