#!/bin/bash
# Auditoría de dependencias de Python (PL-20; DT-41; P-S11; A03:2025, A06:2025). Exporta cada uv.lock (solo dependencias de ejecución, sin
# desarrollo) y lo pasa por pip-audit, que consulta las bases de vulnerabilidades (OSV y PyPI): necesita red. Falla si hay una
# vulnerabilidad conocida o si la auditoría no pudo ejecutarse; no hay ninguna lista de excepciones. Las dependencias con un marcador de
# plataforma que no aplica a Linux (por ejemplo `tzdata` en win32) las omite pip-audit, igual que las omite la imagen.
# `--no-emit-local` excluye las dependencias de ruta (`servicios/ms-agentes/vendor/orjson`): no son artefactos de PyPI y las audita el
# SAST del repositorio, no una base de CVEs. Si un paquete vuelve a PyPI, vuelve a entrar en la auditoría automáticamente.
# El simulador no tiene dependencias de ejecución ni uv.lock. Versiones: pip-audit 2.10.1 (estable vigente el 2026-11-08, publicada el
# 2026-06-10, sin retirar) y uv 0.13.6, la misma que usan los Containerfile.
# AUDITAR_CARPETAS existe solo para probar que esta prueba detecta una dependencia vulnerable. Uso: pruebas/seguridad/auditoria_dependencias.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"; PIP_AUDIT=2.10.1
command -v uv >/dev/null && command -v uvx >/dev/null || { echo "FALLA  hace falta uv (uv y uvx en el PATH)"; exit 1; }
# DT-129: todos los uv.lock del repositorio, no una lista escrita a mano (faltaban ms-conocimiento y ms-ingesta).
carpetas=(${AUDITAR_CARPETAS:-$(cd "$raiz" && ls nucleo/uv.lock servicios/*/uv.lock libs/*/uv.lock | xargs -n1 dirname)})
d=$(mktemp -d); trap 'rm -rf "$d"' EXIT; fallos=0
for c in "${carpetas[@]}"; do
  dir="$c"; [ -d "$dir" ] || dir="$raiz/$c"
  [ -f "$dir/uv.lock" ] || { echo "FALLA  $c: no hay uv.lock"; fallos=$((fallos + 1)); continue; }
  n=$(basename "$c")
  (cd "$dir" && uv export --frozen --no-dev --no-emit-project --no-emit-local -o "$d/$n.txt" >/dev/null 2>"$d/$n.exp") \
    || { echo "FALLA  $c: uv export no funcionó: $(tail -1 "$d/$n.exp")"; fallos=$((fallos + 1)); continue; }
  paquetes=$(grep -cE '^[A-Za-z0-9_.-]+==' "$d/$n.txt")
  if uvx "pip-audit@$PIP_AUDIT" -r "$d/$n.txt" --no-deps --disable-pip --progress-spinner off >"$d/$n.out" 2>&1
  then echo "OK     $c: $paquetes paquetes en el lockfile, sin vulnerabilidades conocidas (pip-audit $PIP_AUDIT)"
  else echo "FALLA  $c: pip-audit informó vulnerabilidades o no pudo ejecutarse"; sed 's/^/         /' "$d/$n.out" | head -12; fallos=$((fallos + 1)); fi
done
if [ "$fallos" -eq 0 ]; then echo "auditoría de dependencias: todo en orden"; else echo "auditoría de dependencias: $fallos fallo(s)"; exit 1; fi
