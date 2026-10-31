#!/bin/bash
# Genera el contrato OpenAPI de C-03 a docs/contratos/ (el esquema NO se publica por el proxy: API9:2023).
set -euo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"; mkdir -p "$raiz/docs/contratos"
podman run --rm -e DJANGO_SECRET_KEY=solo-para-contrato -e DB_PASSWORD=x localhost/fabpilot-nucleo:dev \
  python manage.py spectacular --validate 2>/dev/null > "$raiz/docs/contratos/nucleo.openapi.yaml"
echo "docs/contratos/nucleo.openapi.yaml ($(wc -l < "$raiz/docs/contratos/nucleo.openapi.yaml") líneas)"
