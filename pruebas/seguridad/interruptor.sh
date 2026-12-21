#!/bin/bash
# WP-06 / DT-44: el interruptor de C-04 se lee en cada petición, cubre diagnóstico y conversación,
# deja traza y no depende de un redespliegue. Comprueba la configuración; el comportamiento lo
# prueban los tests de ms-agentes. Uso: pruebas/seguridad/interruptor.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
fallos=0
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../lib/comun.sh"

principal="$raiz/servicios/ms-agentes/src/ms_agentes/arranque/principal.py"
api="$raiz/servicios/ms-agentes/src/ms_agentes/adaptadores/entrada/api.py"
grep -q 'AGENTES_HABILITADOS_FILE' "$principal" \
  && ok 'el interruptor admite archivo montado (sin redesplegar)' \
  || mal 'sin AGENTES_HABILITADOS_FILE'
grep -q 'def agentes_habilitados' "$principal" \
  && ok 'la decisión se calcula en cada petición' \
  || mal 'no hay función de interruptor'
grep -q 'esta_habilitado=agentes_habilitados' "$principal" \
  && ok 'crear_app conecta el interruptor' \
  || mal 'crear_app no conecta el interruptor'
[ "$(grep -c 'if not esta_habilitado()' "$api")" -ge 2 ] \
  && ok 'cubre diagnóstico y conversación' \
  || mal 'el interruptor no cubre las dos rutas al modelo'
grep -q '"agente_deshabilitado"' "$api" \
  && ok 'deja evento en la traza' \
  || mal 'sin evento de traza'
grep -q 'agentes_habilitados' "$raiz/servicios/ms-agentes/tests/integracion/test_api.py" \
  && ok 'hay prueba por estado' \
  || mal 'falta la prueba por estado'

unidad="$raiz/infra/quadlet/ms-agentes.container"
grep -q 'Environment=AGENTES_HABILITADOS_FILE=/app/estado/agentes_habilitados' "$unidad" \
  && grep -q '^Volume=ms-agentes-estado.volume:/app/estado' "$unidad" \
  && ok 'el Quadlet expone el archivo del interruptor' \
  || mal 'el Quadlet no expone el interruptor'

grep -q 'habilitado=agentes_habilitados' "$principal" \
  && ok 'el worker del outbox respeta el interruptor (DT-120)' \
  || mal 'el worker del outbox no consulta el interruptor'

if [ "$fallos" -eq 0 ]; then echo 'interruptor: todo en orden'; else echo "interruptor: $fallos fallo(s)"; exit 1; fi
