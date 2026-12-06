#!/bin/bash
# DT-83: el runbook de rotación existe y el script solo acepta la clave por stdin,
# sin argumentos, sin /tmp y sin exponerla como variable de entorno.
set -euo pipefail
raiz=$(cd "$(dirname "$0")/../.." && pwd)
fallo=0
f(){ echo "FALLA: $*" >&2; fallo=1; }
ok(){ echo "OK     $*"; }

script="$raiz/infra/scripts/rotar-nim.sh"
runbook="$raiz/docs/operacion/rotacion-nim.md"
[ -f "$script" ] || { f "falta infra/scripts/rotar-nim.sh"; exit 1; }
[ -x "$script" ] || f "rotar-nim.sh no es ejecutable"
[ -f "$runbook" ] || f "falta docs/operacion/rotacion-nim.md"

# 1. La clave no se acepta como argumento: cualquier arg que no sea --si se rechaza.
if printf '%s' 'nvapi-corta' | "$script" 'nvapi-corta' >/dev/null 2>&1; then
  f "el script aceptó la clave por argumento"
else
  ok "la clave por argumento se rechaza"
fi

# 2. Falta de confirmación: tampoco rota.
if printf '%s' 'nvapi-corta' | "$script" >/dev/null 2>&1; then
  f "el script rotó sin confirmación explícita"
else
  ok "se exige --si"
fi

# 3. Sin stdin interactivo.
if grep -q 'read -r clave' "$script"; then ok "la clave se lee de stdin"; else f "no se lee de stdin"; fi
if grep -q 'podman secret create --replace nim_api_key' "$script"; then ok "usa --replace sobre nim_api_key"; else f "no usa --replace"; fi

# 4. Ninguna materialización ni exposición de la clave.
if grep -qE '/tmp/|NIM_API_KEY=|\$clave.*>>|tee ' "$script"; then
  f "el script materializa o exporta la clave"
else
  ok "sin /tmp, sin export y sin volcado de la clave"
fi
if grep -q 'unset clave' "$script"; then ok "limpia la variable local"; else f "no limpia la variable local"; fi

# 5. El runbook cubre Podman, Render y la revocación de la clave vieja.
for texto in 'Render' 'podman' 'revocar' 'evaluación con NIM real'; do
  grep -qi "$texto" "$runbook" || f "el runbook no menciona «$texto»"
done
[ "$fallo" -eq 0 ] && echo "OK: rotación de NIM documentada y confinada a stdin"

exit "$fallo"
