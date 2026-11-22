#!/bin/bash
# Prueba de falsificación de tokens de servicio (ADR 0006 v2, PL-07; hallazgo A-1; P-S01, RNF-03). Con las claves REALES de los
# secretos de Podman (jwt_saXX_*), levanta ms-telemetria, ms-prediccion y ms-agentes en una red desechable (modo memoria, que exige MODO=desarrollo desde PL-10) y comprueba
# que un token firmado con la privada de X para la cuenta Y (X≠Y) da 401 en cada servicio, y que el legítimo no. No toca tu pila:
# usa una red, contenedores e imágenes con etiqueta propia (:falsificacion), no reetiqueta :dev y no reinicia nada.
# Nunca imprime claves ni tokens: solo códigos HTTP. Uso: pruebas/seguridad/falsificacion_jwt.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"; red=fabpilot-prueba-falsificacion; etq=falsificacion
for c in sa01 sa02 sa03; do for t in privada publica; do
  podman secret exists "jwt_${c}_$t" 2>/dev/null || { echo "FALLA  falta el secreto jwt_${c}_$t (ejecuta infra/scripts/secretos.sh)"; exit 1; }
done; done
limpiar(){ podman rm -f falsif-telemetria falsif-prediccion falsif-agentes >/dev/null 2>&1 || true; podman network rm "$red" >/dev/null 2>&1 || true; }
trap limpiar EXIT; limpiar
for s in ms-telemetria ms-prediccion ms-agentes; do
  podman build -q -t "localhost/fabpilot-$s:$etq" "$raiz/servicios/$s" >/dev/null || { echo "FALLA  no se pudo construir $s"; exit 1; }
done
podman network create "$red" >/dev/null || exit 1
# Mismos endurecimientos que las unidades Quadlet; cada servicio recibe SOLO las públicas que le corresponden (ADR 0006 v2).
dur=(--detach --rm --network "$red" --read-only --cap-drop all --security-opt no-new-privileges --user 10001 --tmpfs /tmp --tmpfs /run/secrets)
pub(){ echo "--secret=jwt_${1}_publica,type=mount,target=/run/secrets/jwt_${1}_publica"; }
podman run "${dur[@]}" --name falsif-telemetria -e MODO=desarrollo -e PERSISTENCIA=memoria $(pub sa01) $(pub sa02) $(pub sa03) \
  -e JWT_SA_01_PUBLICA_FILE=/run/secrets/jwt_sa01_publica -e JWT_SA_02_PUBLICA_FILE=/run/secrets/jwt_sa02_publica -e JWT_SA_03_PUBLICA_FILE=/run/secrets/jwt_sa03_publica \
  "localhost/fabpilot-ms-telemetria:$etq" >/dev/null || exit 1
podman run "${dur[@]}" --name falsif-prediccion -e MODO=desarrollo -e ADAPTADORES=memoria $(pub sa02) -e JWT_SA_02_PUBLICA_FILE=/run/secrets/jwt_sa02_publica \
  "localhost/fabpilot-ms-prediccion:$etq" >/dev/null || exit 1
podman run "${dur[@]}" --name falsif-agentes -e MODO=desarrollo -e ADAPTADORES=memoria $(pub sa01) -e JWT_SA_01_PUBLICA_FILE=/run/secrets/jwt_sa01_publica \
  "localhost/fabpilot-ms-agentes:$etq" >/dev/null || exit 1
# Cliente: tiene las tres privadas y las tres públicas porque es el atacante de la prueba, no un servicio.
cl=(); for c in sa01 sa02 sa03; do cl+=("--secret=jwt_${c}_privada,type=mount,target=/claves/$c.priv" "--secret=jwt_${c}_publica,type=mount,target=/claves/$c.pub"); done
podman run --rm --network "$red" --user 10001 --entrypoint python "${cl[@]}" --security-opt label=disable \
  -v "$raiz/pruebas/seguridad/falsificacion_jwt.py:/prueba.py:ro" "localhost/fabpilot-ms-agentes:$etq" /prueba.py
