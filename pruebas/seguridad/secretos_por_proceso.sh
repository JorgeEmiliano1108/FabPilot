#!/bin/bash
# A02/A03:2025 — en Render los 3 procesos comparten contenedor: ninguno debe ver una clave privada ajena
# ni la variable original (solo un archivo 0600 con su propia clave). Se ejecuta con binarios sustitutos.
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/bin" "$tmp/captura"

cat > "$tmp/bin/python" <<'SH'
#!/bin/sh
if [ "${1:-}" = "-m" ] && [ "${2:-}" = "uvicorn" ]; then
  shift 2
  exec uvicorn "$@"
fi
exit 0
SH
cat > "$tmp/bin/gunicorn" <<SH
#!/bin/sh
env > "$tmp/captura/django"
exit 0
SH
cat > "$tmp/bin/uvicorn" <<SH
#!/bin/sh
puerto=""
while [ \$# -gt 0 ]; do
  case "\$1" in
    --port) puerto="\$2"; shift 2 ;;
    *) shift ;;
  esac
done
env > "$tmp/captura/uvicorn-\$puerto"
exit 0
SH
chmod +x "$tmp/bin"/*

sed -e "s|cd /app/nucleo|cd \"$tmp\"|" \
    -e 's|/venvs/prediccion/bin/python|python|g' -e 's|/venvs/agentes/bin/python|python|g' \
    "$raiz/infra/render/entrypoint.sh" > "$tmp/entrypoint.sh"

arrancar() {  # valores de PREDICCION_EN_RENDER y AGENTES_EN_RENDER
  rm -f "$tmp/captura"/*
  JWT_SA_01_PRIVADA="CLAVE-SA01" JWT_SA_02_PRIVADA="CLAVE-SA02" JWT_SA_03_PRIVADA="CLAVE-SA03" \
  JWT_SA_01_PUBLICA="PUBLICA-SA01" JWT_SA_02_PUBLICA="PUBLICA-SA02" JWT_SA_03_PUBLICA="PUBLICA-SA03" \
  NIM_API_KEY="CLAVE-NIM" \
  PATH="$tmp/bin:$PATH" CAPTURA="$tmp/captura" PORT=10000 PREDICCION_EN_RENDER="$1" AGENTES_EN_RENDER="$2" INTERVALO_AVISOS_SEGUNDOS=1 \
    timeout 20 sh "$tmp/entrypoint.sh" >/dev/null 2>&1 || true
  sleep 1  # los sustitutos corren en segundo plano
}

fallos=0
comprobar() {  # archivo, variable que debe estar, variables que no deben estar
  archivo="$tmp/captura/$1";esperada="$2";prohibidas="$3"
  [ -f "$archivo" ] || { echo "FALLA  no se capturó el entorno de $1"; fallos=$((fallos+1)); return; }
  if [ -n "$esperada" ] && ! grep -q "^$esperada=" "$archivo"; then
    echo "FALLA  $1 no recibe $esperada"; fallos=$((fallos+1));
  fi
  for v in $prohibidas; do
    if grep -q "^$v=" "$archivo"; then echo "FALLA  $1 ve $v"; fallos=$((fallos+1)); fi
  done
}

todas="JWT_SA_01_PRIVADA JWT_SA_02_PRIVADA JWT_SA_03_PRIVADA"
no_arranca() {  # archivo, servicio
  if [ -f "$tmp/captura/$1" ]; then echo "FALLA  $2 arrancó sin pedirlo"; fallos=$((fallos+1)); fi
}

arrancar true true
comprobar django "" "$todas NIM_API_KEY"
comprobar uvicorn-8001 "JWT_SA_01_PRIVADA_FILE" "$todas NIM_API_KEY"
comprobar uvicorn-8001 "JWT_SA_03_PRIVADA_FILE" ""
comprobar uvicorn-8002 "JWT_SA_02_PRIVADA_FILE" "$todas NIM_API_KEY"

# Por defecto (ADR 0069) solo corre el núcleo, y ni siquiera él ve las claves que nadie usa.
arrancar false false
comprobar django "" "$todas NIM_API_KEY"
no_arranca uvicorn-8001 Predicción
no_arranca uvicorn-8002 "El servicio de agentes"

if [ "$fallos" -eq 0 ]; then echo "claves por proceso: todo en orden"; else echo "claves por proceso: $fallos fallo(s)"; exit 1; fi
