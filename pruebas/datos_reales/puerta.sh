#!/bin/bash
# Puerta de datos reales (PL-80; PLAN_v0.2.md): lista mínima que debe cumplirse ANTES de importar el historial de una planta (RF-18 con datos
# reales). Cada condición sale «cumple» o «FALTA»; si falta alguna, el script sale con 1 y NO se importa. Lee la pila viva y el repositorio;
# no modifica nada. `--rapida` no ejecuta el simulacro de respaldo (se confía en el repositorio, no en la ejecución).
# Uso: pruebas/datos_reales/puerta.sh [--rapida]
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"; faltan=0
ok(){ echo "cumple  $1"; }; falta(){ echo "FALTA   $1"; faltan=$((faltan + 1)); }
decidida(){ grep -q "^| $1 \[decidida\]" "$raiz/docs/MATRIZ_TRAZABILIDAD.md"; }

# 1. v0.1.0 aplicado en la pila: las migraciones de v0.1.0 están en la base viva.
n=$(podman exec postgres-nucleo sh -c 'PGPASSWORD=$(cat /run/secrets/pg_super) psql -h 127.0.0.1 -U postgres -d nucleo -Atc "select count(*) from nucleo.django_migrations where (app=\$\$ordenes\$\$ and name=\$\$0001_initial\$\$) or (app=\$\$bitacora\$\$ and name=\$\$0004_entrada_referencia\$\$) or (app=\$\$cuentas\$\$ and name=\$\$0002_intentodeacceso\$\$)"' 2>/dev/null)
[ "${n:-0}" = 3 ] && ok "1. v0.1.0 aplicado en la pila (migraciones de ordenes, bitácora y cuentas)" || falta "1. v0.1.0 no está aplicado en la pila (migraciones: ${n:-?} de 3)"

# 2. Respaldo cifrado y restauración probada (DT-39).
if [ -x "$raiz/infra/scripts/respaldar.sh" ] && [ -x "$raiz/infra/scripts/restaurar.sh" ]; then
  if [ "${1:-}" = --rapida ]; then ok "2. respaldar.sh y restaurar.sh existen (simulacro no ejecutado: --rapida)"
  elif "$raiz/pruebas/seguridad/respaldo.sh" >/dev/null 2>&1; then ok "2. respaldo cifrado y simulacro de restauración con las mismas filas (P-S20)"
  else falta "2. pruebas/seguridad/respaldo.sh falla"; fi
else falta "2. no existen respaldar.sh y restaurar.sh"; fi

# 3. RPO, RTO y retención decididos y aviso de privacidad (D-30; PL-34).
if decidida D-30 && [ -s "$raiz/docs/seguridad/privacidad.md" ]; then ok "3. D-30 decidida y privacidad.md existe"
else falta "3. D-30 sin decidir o falta docs/seguridad/privacidad.md"; fi

# 4. Roles Administrador y Técnico con matriz de denegación comprobada (D-33; PL-79).
if decidida D-33 && "$raiz/pruebas/permisos/generar_matriz_de_acceso.py" --comprobar >/dev/null 2>&1; then ok "4. D-33 decidida y la matriz de acceso coincide con la Matriz §6.1"
else falta "4. D-33 sin decidir o la matriz de acceso no coincide con la Matriz §6.1"; fi

# 5. Aislamiento por PYME probado también en alertas y borradores (P-S02).
if [ -d "$raiz/nucleo/aplicaciones/alertas" ] && grep -q "xfail" "$raiz/nucleo/tests/test_alertas_internas.py" 2>/dev/null; then falta "5. las alertas siguen sin existir (xfail en test_alertas_internas.py)"
elif [ -d "$raiz/nucleo/aplicaciones/alertas" ]; then ok "5. alertas con su prueba de aislamiento (revisar P-S02 de borradores)"
else falta "5. no existe la app de alertas (PL-44, PL-47)"; fi

# 6. Importación CSV con sus pruebas de seguridad (P-S18; PL-32, PL-33).
if ls "$raiz"/nucleo/tests/test_importacion_csv*.py >/dev/null 2>&1; then ok "6. existen las pruebas de la importación CSV (P-S18)"; else falta "6. no existen las pruebas de la importación CSV (nucleo/tests/test_importacion_csv*.py)"; fi

# 7. Sin datos personales hacia las trazas ni hacia el modelo (RNF-06; PL-43).
if [ -f "$raiz/servicios/ms-agentes/tests/integracion/test_privacidad_de_trazas.py" ]; then ok "7. existe la prueba de privacidad de las trazas"; else falta "7. falta servicios/ms-agentes/tests/integracion/test_privacidad_de_trazas.py"; fi

# 8. Certificado válido o HTTP interno aceptado por escrito (D-35; PL-72).
if decidida D-35; then ok "8. D-35 decidida"; else falta "8. D-35 sin decidir (certificado autofirmado y tráfico interno en HTTP)"; fi

if [ "$faltan" -eq 0 ]; then echo "puerta de datos reales: ABIERTA"; else echo "puerta de datos reales: CERRADA ($faltan condición(es) faltan)"; exit 1; fi
