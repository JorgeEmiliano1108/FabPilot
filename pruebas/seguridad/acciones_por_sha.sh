#!/bin/bash
# Toda acción de GitHub Actions va fijada por SHA completo, con su etiqueta al lado (DT-09, DT-01; A08:2025, A03:2025).
# Una etiqueta (`@v4`) o una rama se pueden mover: el mismo commit del repositorio ejecutaría código distinto mañana. El SHA de 40
# caracteres no se mueve; el comentario `# vX.Y.Z` existe para que una persona sepa qué versión es sin consultar GitHub.
# Reglas:
#   1. Cada `uses:` de una acción externa cumple `owner/repo@<40 hex>` y lleva `# vX.Y.Z` en la misma línea.
#   2. Las acciones locales (`./ruta`) se permiten tal cual: viven en este repositorio y quedan fijadas por el propio commit.
#   3. `uses: docker://…` se rechaza: una imagen se fija por digest (`docker://imagen@sha256:…`), no por etiqueta.
# FLUJOS existe solo para probar que esta prueba detecta un flujo mal fijado. Uso: pruebas/seguridad/acciones_por_sha.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
flujos="${FLUJOS:-$raiz/.github/workflows}"
fallos=0; acciones=0
ok(){ echo "OK     $1"; }; mal(){ echo "FALLA  $1"; fallos=$((fallos + 1)); }

[ -d "$flujos" ] || { echo "FALLA  no existe $flujos"; exit 1; }
shopt -s nullglob
archivos=("$flujos"/*.yml "$flujos"/*.yaml)
[ ${#archivos[@]} -gt 0 ] || { echo "FALLA  no hay flujos en $flujos"; exit 1; }

for archivo in "${archivos[@]}"; do
  nombre=${archivo#"$raiz"/}
  while IFS= read -r entrada; do
    linea_num=${entrada%%:*}
    linea=${entrada#*:}
    referencia=${linea#*uses:}
    comentario=""
    if [[ "$referencia" == *"#"* ]]; then comentario="${referencia#*#}"; fi
    referencia=${referencia%%#*}
    referencia=$(printf '%s' "$referencia" | tr -d '[:space:]')
    if [ -z "$referencia" ]; then mal "$nombre:$linea_num uses: sin referencia"; continue; fi
    case "$referencia" in
      ./*) ok "$nombre:$linea_num acción local $referencia" ;;
      docker://*) mal "$nombre:$linea_num $referencia: una imagen se fija por digest (@sha256:…), no por etiqueta" ;;
      *@*)
        sha=${referencia##*@}
        if [[ ! "$sha" =~ ^[0-9a-f]{40}$ ]]; then
          mal "$nombre:$linea_num $referencia no está fijada por SHA completo (40 hex minúsculas)"
        elif [[ ! "$comentario" =~ ^[[:space:]]*v[0-9]+(\.[0-9]+)*[[:space:]]*$ ]]; then
          mal "$nombre:$linea_num $referencia: falta el comentario con la etiqueta (por ejemplo # v4.2.2)"
        else
          acciones=$((acciones + 1)); ok "$nombre:$linea_num ${referencia%@*} fijada por SHA (${comentario//[[:space:]]/})"
        fi ;;
      *) mal "$nombre:$linea_num $referencia no tiene SHA ni es acción local" ;;
    esac
  done < <(grep -nE '^[[:space:]]*(-[[:space:]]+)?uses:' "$archivo" || true)
done

# Un flujo sin ninguna acción externa también pasaría el bucle; se avisa para no dar por buena una comprobación vacía.
if [ "$acciones" -eq 0 ] && [ "$fallos" -eq 0 ]; then mal "no se encontró ninguna acción externa fijada por SHA en $flujos"; fi
if [ "$fallos" -eq 0 ]; then echo "acciones por SHA: $acciones acción(es) en orden"; else echo "acciones por SHA: $fallos fallo(s)"; exit 1; fi
