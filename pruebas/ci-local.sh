#!/bin/bash
# Reproduce en local, con Podman, las etapas de .github/workflows/ci.yml (DT-01).
# Termina en 0 solo si TODAS las etapas ejecutadas pasan; las omitidas se listan aparte y no cuentan como paso.
#
# Uso: pruebas/ci-local.sh [--seguridad] [--solo etapa[,etapa...]]
#   Etapas por defecto (job «python» y contratos del job «seguridad»): lint (imports sin usar y errores de sintaxis, S1), generado (el código de seguridad de los servicios sale de una sola fuente, S2; va antes de las pruebas para que no prueben copias viejas), nucleo, arquitectura, servicios, contratos, montajes (claves de servicio por contenedor, PL-07), libs (las librerías compartidas, S2), modo (sin memoria en producción, PL-10), acciones (las acciones de GitHub van fijadas por SHA, DT-09), paridad (el CI de GitHub equivale a este script, AU-1), permisos (la matriz de acceso de las pruebas coincide con la Matriz §6.1, PL-14a)
#   app            job «app»: flutter analyze y flutter test (se omite si Flutter no está instalado)
#   --seguridad    añade semgrep, gitleaks, trivy, sinpip (imágenes finales sin pip, PL-18) roles (migraciones con el privilegio mínimo de svc_django, PL-08/09) pipaudit (vulnerabilidades en los uv.lock, PL-20) dartapp (vulnerabilidades en el pubspec.lock de la app, DT-41) base (base de las imágenes Python al día, PL-19b) y proxy (cabeceras, API interna y límite de ritmo, AU-4) (descargan imágenes y reglas de la red; Semgrep con
#                  las reglas fijadas y --metrics=off evitan descargas cambiantes y métricas)
#   --solo ...     ejecuta solo las etapas indicadas, por ejemplo: --solo arquitectura,servicios
set -uo pipefail
raiz="$(cd "$(dirname "$0")/.." && pwd)"
cd "$raiz"

SEGURIDAD=0; SOLO=""
while [ $# -gt 0 ]; do
  case "$1" in
    --seguridad) SEGURIDAD=1 ;;
    --solo) SOLO="${2:-}"; shift ;;
    -h|--ayuda) sed -n 2,11p "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "opción desconocida: $1 (ver --ayuda)"; exit 2 ;;
  esac
  shift
done

resultados=(); fallos=0; tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

seleccionada() { [ -z "$SOLO" ] || [[ ",$SOLO," == *",$1,"* ]]; }

etapa() {  # etapa <nombre> <función o comando...>
  local nombre=$1; shift
  seleccionada "$nombre" || return 0
  echo; echo "=== $nombre"
  if "$@"; then resultados+=("OK        $nombre"); else resultados+=("FALLA     $nombre"); fallos=$((fallos + 1)); fi
}

omitir() { seleccionada "$1" && { echo; echo "=== $1: omitida ($2)"; resultados+=("OMITIDA   $1 ($2)"); }; return 0; }

# Job «python»
servicios() { local s; for s in ms-telemetria ms-prediccion ms-agentes simulador; do pruebas/ejecutar_servicio.sh "$s" || return 1; done; }

# Job «seguridad»: contratos sin cambios sin documentar
contratos() {
  infra/scripts/construir.sh nucleo ms-telemetria ms-prediccion ms-agentes \
    && infra/scripts/contrato.sh && infra/scripts/contratos-servicios.sh \
    && git diff --exit-code -- docs/contratos
}

# Job «app»
app() { (cd app && flutter pub get && flutter analyze && flutter test); }

# Job «seguridad» (opcional): mismas versiones que el CI. --security-opt label=disable evita reetiquetar el repo con SELinux.
semgrep()  { podman run --rm --security-opt label=disable -v "$raiz:/src" docker.io/semgrep/semgrep:1.183.0 semgrep scan --config p/python --config p/django --config p/dockerfile --metrics=off --severity ERROR --error /src; }
# P-S13: sin secretos en el repositorio (el escaneo de imágenes lo hace Trivy).
gitleaks() { podman run --rm --security-opt label=disable -v "$raiz:/repo" docker.io/zricethezav/gitleaks:v8.30.1 detect --source /repo --redact; }
trivy() {  # escanea TODAS las imágenes y falla al final: abortar en la primera ocultaría las demás
  infra/scripts/construir.sh proxy nucleo ms-telemetria ms-prediccion ms-agentes ms-conocimiento ms-ingesta simulador || return 1
  local c rc=0
  for c in proxy nucleo ms-telemetria ms-prediccion ms-agentes ms-conocimiento ms-ingesta simulador; do
    podman create --name "trivy-$c" "localhost/fabpilot-$c:dev" >/dev/null 2>&1 || return 1
    podman export "trivy-$c" -o "$tmp/$c.tar" || return 1
    podman rm "trivy-$c" >/dev/null 2>&1 || true
    echo "--- trivy: $c"
    podman run --rm --security-opt label=disable -v "$tmp:/w" docker.io/aquasec/trivy:0.76.1 filesystem "/w/$c.tar" --severity CRITICAL,HIGH --exit-code 1 --ignore-unfixed || rc=1
  done
  return $rc
}

etapa lint         pruebas/lint.sh
etapa tipos        pruebas/tipos.sh
etapa generado     infra/scripts/generar-seguridad.py --comprobar
etapa versiones    pruebas/seguridad/versiones_unicas.sh
etapa nucleo       pruebas/ejecutar_nucleo.sh
etapa arquitectura pruebas/ejecutar_arquitectura.sh
etapa servicios    servicios
etapa contratos    contratos
etapa montajes     pruebas/seguridad/montajes_de_claves.sh
etapa libs         pruebas/ejecutar_libs.sh
etapa modo         pruebas/seguridad/modo_de_produccion.sh
etapa logjson      pruebas/seguridad/log_json.sh
etapa integracion  pruebas/integracion_de_ramas.sh
etapa acciones     pruebas/seguridad/acciones_por_sha.sh
etapa sininfra    pruebas/seguridad/sin_infra_en_ui.sh
etapa unproceso   pruebas/seguridad/servicios_un_proceso.sh
etapa tlsconfig   pruebas/seguridad/tls_interno.sh
etapa handshake   pruebas/seguridad/handshake_tls.sh
etapa emuladores  pruebas/seguridad/matriz_de_emuladores.sh
etapa paridad      pruebas/seguridad/paridad_ci.sh
etapa permisos     pruebas/permisos/generar_matriz_de_acceso.py --comprobar
etapa trazabilidad pruebas/trazabilidad.sh
if command -v flutter >/dev/null 2>&1; then etapa app app; else omitir app "Flutter no está instalado"; fi
if [ "$SEGURIDAD" = 1 ]; then
  etapa semgrep semgrep; etapa gitleaks gitleaks; etapa trivy trivy
  etapa sinpip pruebas/seguridad/sin_pip.sh
  etapa sinpruebas pruebas/seguridad/sin_pruebas_en_imagen.sh
  etapa roles pruebas/seguridad/roles_y_migraciones.sh
  etapa lecturas pruebas/seguridad/lecturas_solo_insercion.sh
  etapa pipaudit pruebas/seguridad/auditoria_dependencias.sh
  etapa dartapp pruebas/seguridad/auditoria_dart.sh
  etapa base pruebas/seguridad/base_de_imagenes.sh
  etapa proxy pruebas/seguridad/cabeceras_del_proxy.sh
  etapa digests pruebas/seguridad/imagenes_por_digest.sh
  etapa sbom pruebas/seguridad/sbom.sh
  etapa secretosproceso pruebas/seguridad/secretos_por_proceso.sh
  etapa limites pruebas/seguridad/limites_de_recursos.sh
  etapa tls pruebas/seguridad/hardening_tls.sh
  etapa interruptor pruebas/seguridad/interruptor.sh
  etapa nim pruebas/seguridad/p_s13_secretos_nim.sh
else
  omitir semgrep "usa --seguridad"; omitir gitleaks "usa --seguridad"; omitir trivy "usa --seguridad"; omitir sinpip "usa --seguridad"; omitir roles "usa --seguridad"; omitir lecturas "usa --seguridad"; omitir pipaudit "usa --seguridad"; omitir dartapp "usa --seguridad"; omitir base "usa --seguridad"; omitir proxy "usa --seguridad"; omitir digests "usa --seguridad"; omitir sbom "usa --seguridad"; omitir secretosproceso "usa --seguridad"; omitir limites "usa --seguridad"; omitir tls "usa --seguridad"; omitir interruptor "usa --seguridad"; omitir nim "usa --seguridad"
fi

echo; echo "=== Resumen"; printf '%s\n' "${resultados[@]}"
if [ "$fallos" -gt 0 ]; then echo "ci-local: $fallos etapa(s) fallaron"; exit 1; fi
omitidas=$(printf '%s\n' "${resultados[@]}" | grep -c '^OMITIDA' || true)
echo "ci-local: todas las etapas ejecutadas pasaron ($omitidas omitida(s), no cuentan como paso)"
