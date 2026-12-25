#!/bin/bash
# Los documentos VIGENTES no pueden contradecir al árbol: rutas que no existen, el 501 de RF-13 (ya implementado) o un
# bloqueo de liberación que ya está cerrado. Los planes, ADR y evidencias son históricos y quedan fuera.
# Uso: pruebas/documentos_vigentes.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/.." && pwd)"
source "$raiz/pruebas/lib/comun.sh"
cd "$raiz" || exit 1

mapfile -t vigentes < <(git ls-files README.md DESIGN.md CONTEXT.md AGENTS.md SECURITY.md docs/README.md docs/MATRIZ_TRAZABILIDAD.md \
  'docs/arquitectura/*.md' 'docs/operacion/*.md' 'docs/diseno/*.md' docs/calidad/iso25010.md docs/calidad/model-card.md)

rotas=$(python3 -I - "${vigentes[@]}" <<'PY'
import os, re, sys
for f in sys.argv[1:]:
    texto = open(f, encoding="utf-8").read()
    citas = re.findall(r'`((?:nucleo|servicios|app|infra|pruebas|docs|libs|simulador|\.github)/[\w\-./]+\.(?:py|dart|sh|md|yml|yaml|conf|tpl|container|timer|json|toml))', texto)
    enlaces = [os.path.normpath(os.path.join(os.path.dirname(f), m)) for m in re.findall(r'\]\((?!https?:|mailto:|javascript:)([^)#\s]+)', texto)]
    for ruta in sorted(set(citas + enlaces)):
        # Se admite la ruta relativa al propio documento o a la app (así las citan DESIGN y arquitectura/frontend).
        if not any(os.path.exists(c) for c in (ruta, os.path.join(os.path.dirname(f), ruta))):
            print(f"{f} -> {ruta}")
PY
)
if [ -z "$rotas" ]; then ok "las rutas citadas en los documentos vigentes existen"; else mal "rutas inexistentes: $(tr '\n' ';' <<<"$rotas")"; fi

falsos=$(grep -nE '501' "${vigentes[@]}" | grep -iE 'RF-13|sincroniz|servidor|cola offline' | cut -d: -f1,2 | tr '\n' ' ')
if [ -z "$falsos" ]; then ok "ningún documento vigente dice que RF-13 responde 501"; else mal "RF-13 descrito como 501 (está implementado): $falsos"; fi

cerrados=$(python3 -I - docs/deuda-tecnica.md <<'PY'
import re, sys
texto = open(sys.argv[1], encoding="utf-8").read()
hechas = {m[1] for l in texto.splitlines() if (m := re.match(r"\| (DT-\d+) \|", l))
          and re.match(r"(Hecha|Cerrada)", re.sub(r"[*~]", "", l.rstrip().rstrip("|").split(" | ")[-1]).strip())}
tabla = texto.split("## Efecto en la liberación")[1].split("\n## ")[0]
print(" ".join(sorted(hechas & set(re.findall(r"DT-\d+", tabla)))))
PY
)
if [ -z "$cerrados" ]; then ok "«Efecto en la liberación» no lista deuda ya cerrada"; else mal "«Efecto en la liberación» lista filas cerradas: $cerrados"; fi

# Un ADR que otro sustituye no puede seguir como si nada: su línea «Estado» debe decir «sustituida».
sin_marcar() {
  python3 -I - "$1" <<'PY'
import glob, os, re, sys
estados = {}
for f in glob.glob(os.path.join(sys.argv[1], "[0-9]*.md")):
    linea = next((l for l in open(f, encoding="utf-8") if l.startswith("Estado:")), "")
    estados[os.path.basename(f)[:4]] = linea
malos = {objetivo for linea in estados.values()
         for objetivo in re.findall(r"(?<!lo )[Ss]ustituye (?:al |el |la propuesta del )ADR (\d{4})", linea)
         if objetivo in estados and not estados[objetivo].startswith("Estado: sustituida")}
print(" ".join(sorted(malos)))
PY
}
pendientes=$(sin_marcar docs/adr)
if [ -z "$pendientes" ]; then ok "todo ADR sustituido lo dice en su estado"; else mal "ADR sustituidos sin marcar: $pendientes"; fi

# Control negativo: con dos ADR inventados el chequeo tiene que señalar al sustituido.
tmp=$(mktemp -d)
printf 'Estado: propuesta\n' >"$tmp/0001-a.md"
printf 'Estado: aceptada. Sustituye la propuesta del ADR 0001.\n' >"$tmp/0002-b.md"
if [ "$(sin_marcar "$tmp")" = "0001" ]; then ok "detecta un ADR sustituido que sigue en propuesta"; else mal "el control de ADR sustituidos no detecta nada"; fi
rm -r "$tmp"

[ "$fallos" -eq 0 ] && echo "documentos vigentes: todo en orden" || { echo "documentos vigentes: $fallos fallo(s)"; exit 1; }
