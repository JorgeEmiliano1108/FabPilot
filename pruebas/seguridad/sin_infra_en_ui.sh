#!/bin/bash
# La presentación de la app no conoce la infraestructura del servidor: ni la URL del proxy, ni su host.
# La auditoría del 2026-12-09 encontró el host del backend en la pantalla pública de acceso (CWE-200):
# el enlace «Ver diagnóstico» del login mostraba servidor, versión y el cuerpo del último error.
# El host solo se usa en la capa de datos (`diagnostico.dart`) y, si soporte lo necesita, viaja dentro
# del informe que se copia al pulsar «Copiar informe para soporte», nunca en la pantalla.
# Reglas:
#   1. En app/lib/**/presentacion/ y app/lib/ui/ no aparecen `urlDelProxy`, `API_URL`, `hostDelServidor`
#      ni `String.fromEnvironment`.
#   2. La autoprueba comprueba que la regla detecta una violación de verdad: una regla que nunca falla
#      no protege de nada.
# Uso: pruebas/seguridad/sin_infra_en_ui.sh   (UI=/ruta para revisar otro árbol)
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
ui="${UI:-$raiz/app/lib}"
patron='urlDelProxy|API_URL|hostDelServidor|String\.fromEnvironment'
fallos=0
ok(){ echo "OK     $1"; }; mal(){ echo "FALLA  $1"; fallos=$((fallos + 1)); }

# Líneas que violan la regla en un árbol: solo cuentan las capas de presentación.
hay_violaciones() {
  grep -rnE "$patron" "$1" --include=*.dart 2>/dev/null | grep -E "/(presentacion|ui)/" || true
}

# Autoprueba con un árbol de mentira: sin esto, un patrón mal escrito pasaría siempre.
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/presentacion"
echo "final host = hostDelServidor(urlDelProxy);" > "$tmp/presentacion/falsa.dart"
if [ -z "$(hay_violaciones "$tmp")" ]; then mal "la autoprueba no detectó una violación evidente"; else ok "la autoprueba detecta una violación"; fi

[ -d "$ui" ] || { echo "FALLA  no existe $ui"; exit 1; }
violaciones="$(hay_violaciones "$ui")"
if [ -n "$violaciones" ]; then
  while IFS= read -r linea; do mal "${linea#"$raiz"/}"; done <<< "$violaciones"
else
  ok "ninguna pantalla toca la infraestructura del servidor"
fi

if [ "$fallos" -eq 0 ]; then echo "sin infraestructura en la UI: en orden"; else echo "sin infraestructura en la UI: $fallos fallo(s)"; exit 1; fi
