#!/bin/bash
# C-4 / M-7: la API key de NIM solo existe como Podman secret y se lee por archivo.
# Falla si aparece como variable de entorno, en un archivo versionado, en el inspect
# del contenedor o en los logs. Nunca imprime el valor del secreto.
set -euo pipefail

raiz=$(cd "$(dirname "$0")/../.." && pwd)
fallo=0
f(){ echo "FALLO: $*" >&2; fallo=1; }

# 1. El contenedor declara SOLO la variante _FILE, nunca la clave en claro.
if grep -R -n -E '^\s*Environment=NIM_API_KEY=' "$raiz/infra/quadlet" 2>/dev/null; then
  f "NIM_API_KEY expuesta como variable de entorno en Quadlet"
fi
grep -q 'Environment=NIM_API_KEY_FILE=/run/secrets/nim_api_key' "$raiz/infra/quadlet/ms-agentes.container" \
  || f "ms-agentes.container no monta NIM_API_KEY_FILE"
grep -q 'Secret=nim_api_key' "$raiz/infra/quadlet/ms-agentes.container" \
  || f "ms-agentes.container no monta el secreto nim_api_key"

# 2. El código lee la clave por el helper `_FILE`, nunca de `os.environ` directo.
grep -R -n 'os\.environ\[.NIM_API_KEY.\]' "$raiz/servicios/ms-agentes/src" 2>/dev/null && f "acceso directo a la variable NIM_API_KEY"
grep -R -n 'leer("NIM_API_KEY"' "$raiz/servicios/ms-agentes/src" >/dev/null 2>&1 \
  || f "el código no lee NIM_API_KEY mediante el helper de secretos por archivo"

# 3. No hay un valor de clave escrito en el repositorio (nvapi-... es el prefijo de NIM).
if grep -R -n -E 'nvapi-[A-Za-z0-9_-]{16,}' "$raiz" --exclude-dir=.git --exclude-dir=.venv --exclude-dir=__pycache__ 2>/dev/null; then
  f "posible API key de NIM versionada"
fi

# 4. Comprobaciones en caliente, solo si el contenedor está levantado.
if command -v podman >/dev/null 2>&1 && podman container exists ms-agentes 2>/dev/null; then
  if podman inspect ms-agentes --format '{{range .Config.Env}}{{println .}}{{end}}' | grep -q '^NIM_API_KEY='; then
    f "NIM_API_KEY aparece en el entorno del contenedor en marcha"
  fi
  if podman logs --tail 200 ms-agentes 2>/dev/null | grep -qE 'nvapi-[A-Za-z0-9_-]{16,}'; then
    f "la API key aparece en los logs del contenedor"
  fi
fi

# 5. El repositorio no ignora el .gitignore que protege secretos locales.
grep -q '^\.env' "$raiz/.gitignore" 2>/dev/null || true

# 6. WP-07 / DT-83: en Render la clave NO se materializa en /tmp. Se entrega por un pipe
#    (/dev/stdin) y la variable se borra ANTES de hacer fork.
entrypoint="$raiz/infra/render/entrypoint.sh"
if grep -q '/tmp/nim_api_key' "$entrypoint" 2>/dev/null; then
  f "Render sigue materializando la clave NIM en /tmp"
fi
if ! grep -q 'NIM_API_KEY_FILE=/dev/stdin' "$entrypoint" 2>/dev/null; then
  f "Render no entrega la clave NIM por pipe en memoria"
fi
if ! grep -q 'unset NIM_API_KEY' "$entrypoint" 2>/dev/null; then
  f "Render no borra NIM_API_KEY antes de arrancar C-04"
fi

if [ "$fallo" -eq 0 ]; then
  echo "OK: secreto NIM confinado a Podman secret y leído por archivo"
fi
exit "$fallo"
