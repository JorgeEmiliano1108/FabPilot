#!/bin/bash
# Imports sin usar, nombres sin definir y errores de sintaxis en todo el Python del repositorio (S1, auditoría 2026-11-09, R12).
# Reglas F (pyflakes) y E9 (errores de sintaxis y de E/S) de ruff 0.17.2 (estable más reciente con al menos dos semanas, publicada el
# 2026-10-22). No usa la configuración de ningún proyecto (--isolated) y respeta .gitignore, así que no mira los entornos virtuales.
# Se limita a F y E9 a propósito: son las que señalan código muerto o roto sin discutir estilo. Ampliarlas es una decisión aparte.
# Uso: pruebas/lint.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/.." && pwd)"
command -v uvx >/dev/null || { echo "FALLA  hace falta uv (uvx en el PATH)"; exit 1; }
cd "$raiz" || exit 1
if uvx ruff@0.17.2 check --isolated --no-cache --select F,E9 --output-format concise libs nucleo servicios simulador pruebas
then echo "lint: todo en orden"; else echo "lint: ruff informó hallazgos"; exit 1; fi
