#!/bin/bash
# Registra el dispositivo del simulador (SA-05) y guarda su token como Podman secret; el token no se imprime ni toca el disco.
# Uso: alta-simulador.sh <id_dispositivo> <pyme_id> <maquina_id>   → crea el secret token_<id con _>
set -euo pipefail
id="$1"; secret="token_${id//-/_}"
podman secret exists "$secret" && { echo "ya existe: $secret"; exit 0; }
"$(dirname "$0")/registrar-dispositivo.sh" "$id" "$2" "$3" | tr -d '\n' | podman secret create "$secret" - >/dev/null
echo "creado: $secret"
