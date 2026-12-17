#!/bin/bash
# Montaje mínimo de claves de servicio (ADR 0006 v2, PL-07; hallazgo A-1; RNF-03, RNF-09, Matriz §6.2).
# Lee las unidades Quadlet y comprueba, contra la tabla del ADR, que cada contenedor monta SOLO las claves que necesita:
# su privada (si firma) y las públicas de quien lo llama. Ninguna privada ajena, ninguna clave HMAC antigua (clave_sa0X),
# cada privada en un solo contenedor y con modo 0400 para el usuario del contenedor. No necesita Podman ni lee secretos.
# Uso: pruebas/seguridad/montajes_de_claves.sh   (QUADLET_DIR y SECRETOS_SH existen solo para probar que esta prueba detecta errores)
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
dir="${QUADLET_DIR:-$raiz/infra/quadlet}"; secretos="${SECRETOS_SH:-$raiz/infra/scripts/secretos.sh}"
fallos=0; ok(){ echo "OK     $1"; }; mal(){ echo "FALLA  $1"; fallos=$((fallos + 1)); }

# Tabla del ADR 0006 v2 (reparto de claves). Cualquier contenedor que no figure aquí no debe montar ninguna clave de servicio.
# C-03 firma SA-02 hacia C-04/C-10 y SA-06 hacia C-11; C-04 firma SA-02 hacia las herramientas.
# Una cuenta puede firmar en más de un contenedor si ambos la necesitan: lo que se prohíbe es que
# un contenedor monte una privada que no le corresponde.
declare -A PRIVADA=( [ms-agentes]="sa02" [ms-prediccion]="sa03" [django]="sa01 sa02 sa06" )
# ms-agentes verifica SA-01 (diagnóstico) y SA-02 (conversación): cada ruta exige la suya (DT-90).
declare -A PUBLICAS=( [ms-agentes]="sa01 sa02" [ms-prediccion]="sa02" [ms-telemetria]="sa01 sa02 sa03" [django]="sa02 sa03" [ms-conocimiento]="sa02" [ms-ingesta]="sa06" )

[ -d "$dir" ] || { echo "FALLA  no existe $dir"; exit 1; }
unidades=$(cd "$dir" && ls ./*.container 2>/dev/null | sed 's|^\./||; s|\.container$||')
[ -n "$unidades" ] || { echo "FALLA  no hay unidades .container en $dir"; exit 1; }

for u in $unidades; do
  f="$dir/$u.container"
  esperado=$( { for c in ${PRIVADA[$u]:-}; do echo "jwt_${c}_privada"; done; for c in ${PUBLICAS[$u]:-}; do echo "jwt_${c}_publica"; done; } | sort)
  montado=$(sed -n 's/^Secret=\([^,]*\),.*/\1/p' "$f" | grep -E '^(jwt_|clave_sa)' | sort)
  if [ "$esperado" = "$montado" ]; then
    if [ -n "$esperado" ]; then ok "$u: monta solo $(echo $esperado)"; else ok "$u: no monta ninguna clave de servicio"; fi
  else
    mal "$u: claves montadas distintas de las del ADR"
    sobra=$(comm -13 <(echo "$esperado") <(echo "$montado")); falta=$(comm -23 <(echo "$esperado") <(echo "$montado"))
    [ -z "$sobra" ] || echo "         sobra: $(echo $sobra)"; [ -z "$falta" ] || echo "         falta: $(echo $falta)"
  fi
  # Cada clave montada llega por su variable VAR_FILE con la ruta del montaje; las privadas, solo lectura del dueño.
  for n in $(echo "$montado" | grep '^jwt_'); do
    cuenta=${n#jwt_}; cuenta=${cuenta%%_*}; tipo=${n##*_}; num=${cuenta#sa}
    var="JWT_SA_${num}_$(echo "$tipo" | tr a-z A-Z)_FILE"
    grep -qxF "Environment=$var=/run/secrets/$n" "$f" && ok "$u: $var apunta a /run/secrets/$n" || mal "$u: falta Environment=$var=/run/secrets/$n"
    grep -qE "^Secret=$n,.*target=/run/secrets/$n(,|$)" "$f" || mal "$u: $n no se monta en /run/secrets/$n"
    if [ "$tipo" = privada ]; then
      linea=$(grep "^Secret=$n," "$f")
      case "$linea" in *mode=0400*) ;; *) mal "$u: $n sin mode=0400";; esac
      case "$linea" in *uid=10001*) ;; *) mal "$u: $n sin uid=10001 (el usuario del contenedor)";; esac
    fi
  done
  # Ninguna variable de clave sin su montaje (una variable huérfana indica una configuración vieja).
  for var in $(sed -n 's/^Environment=\(JWT_SA_[0-9]*_[A-Z]*\)_FILE=.*/\1/p' "$f"); do
    n=$(echo "$var" | sed -E 's/^JWT_SA_([0-9]+)_([A-Z]+)$/jwt_sa\1_\2/' | tr A-Z a-z)
    echo "$montado" | grep -qxF "$n" || mal "$u: ${var}_FILE sin el montaje de $n"
  done
done

# DT-66: TODO secreto montado pertenece al usuario del contenedor y es solo lectura para él.
# No solo las privadas JWT: también BD, TLS, Django, Stripe, NIM y el token del simulador.
for u in $unidades; do
  f="$dir/$u.container"
  uid=$(sed -n 's/^User=//p' "$f" | head -1)
  [ -n "$uid" ] || { mal "$u: sin User=; no se puede fijar el dueño del secreto"; continue; }
  for linea in $(grep '^Secret=' "$f" || true); do
    nombre=${linea#Secret=}; nombre=${nombre%%,*}
    case "$linea" in
      *"uid=$uid,mode=0400"*) ;;
      *) mal "$u: $nombre sin uid=$uid,mode=0400" ;;
    esac
  done
done
ok "todos los secretos montados son del usuario de su contenedor y modo 0400 (si no hay fallos)"

# Cada privada está exactamente en los contenedores que la tabla autoriza (puede ser más de uno).
for c in sa01 sa02 sa03 sa06; do
  esperado=$(for u in $unidades; do for p in ${PRIVADA[$u]:-}; do [ "$p" = "$c" ] && echo "$u"; done; done | sort)
  montados=$(grep -l "^Secret=jwt_${c}_privada," "$dir"/*.container 2>/dev/null | xargs -r -n1 basename | sed 's/\.container$//' | sort)
  if [ "$esperado" = "$montados" ]; then
    ok "jwt_${c}_privada solo en $(echo $esperado | tr '\n' ' ')"
  else
    mal "jwt_${c}_privada: esperado [$(echo $esperado | tr '\n' ' ')], montado [$(echo $montados | tr '\n' ' ')]"
  fi
done

# Sin restos de la clave HMAC (HS256) ni en las unidades, ni en el script que crea los secretos.
# Las líneas de comentario no cuentan: solo importa lo que se monta, se configura o se crea.
restos=$(for f in "$dir"/*.container "$secretos"; do grep -vE '^[[:space:]]*#' "$f" | grep -q 'clave_sa0\|CLAVE_SA_0' && basename "$f"; done)
if [ -n "$restos" ]
then mal "quedan referencias a clave_sa0X o CLAVE_SA_0X en: $(echo $restos)"
else ok "ninguna referencia a clave_sa0X ni CLAVE_SA_0X (HS256 retirado)"; fi

if [ "$fallos" -eq 0 ]; then echo "montajes de claves: todo en orden"; else echo "montajes de claves: $fallos fallo(s)"; exit 1; fi
