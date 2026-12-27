#!/bin/bash
# La imagen de la demo arranca con la base tal como la da Render (ADR 0040): un único usuario, `svc_django`, sin superusuario y dueño de
# las tablas, que además es el de la aplicación. Las pruebas de pytest y el despliegue local migran con otro usuario y no ven esto.
# Parte de una base detenida antes de `bitacora.0006`, con datos, como quedó la de Render. Todo es desechable: no toca tu pila.
# Uso: pruebas/render/arranque_como_render.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"; red=fabpilot-prueba-render; bd=pg-prueba-render; app=app-prueba-render; img=localhost/fabpilot-render:prueba
source "$raiz/infra/versiones.env"  # DT-77: digest único
d=$(mktemp -d)
clave_bd=$(openssl rand -hex 16)  # desechable: la base muere con la prueba
limpiar(){ podman rm -f "$app" "$bd" >/dev/null 2>&1; podman network rm "$red" >/dev/null 2>&1; }
trap 'limpiar; rm -rf "$d"' EXIT; limpiar
falla(){ echo "FALLA  $*"; exit 1; }
sql(){ podman exec "$bd" psql -U postgres -d nucleo -v ON_ERROR_STOP=1 -tAc "$1"; }

podman build -q -f "$raiz/infra/render/Containerfile" -t "$img" "$raiz" >"$d/build" 2>&1 || { tail -5 "$d/build"; falla "la imagen no construye"; }
echo "OK     la imagen construye"
podman network create "$red" >/dev/null || falla "no se pudo crear la red"
podman run -d --rm --name "$bd" --network "$red" --tmpfs /var/lib/postgresql -e POSTGRES_PASSWORD="$clave_bd" "$POSTGRES_ALPINE" >/dev/null || falla "PostgreSQL no arrancó"
for _ in $(seq 60); do podman exec "$bd" pg_isready -U postgres -h 127.0.0.1 >/dev/null 2>&1 && break; sleep 1; done; sleep 2
podman exec "$bd" psql -U postgres -v ON_ERROR_STOP=1 -q -c "CREATE ROLE svc_django LOGIN PASSWORD '$clave_bd'" \
  -c "CREATE DATABASE nucleo OWNER svc_django" || falla "no se pudo preparar la base"

entorno=(-e DATABASE_URL="postgresql://svc_django:$clave_bd@$bd:5432/nucleo" -e DJANGO_SECRET_KEY="$(openssl rand -hex 32)"
  -e DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost -e ADMIN_HABILITADO=false -e PORT=10000 -e NIM_API_KEY=sin-clave
  -e DEMO_CLAVE=Clave-desechable-de-pruebas-1)
for n in 01 02 03; do  # claves de un solo uso, nunca las reales
  openssl genpkey -algorithm ed25519 -out "$d/$n" 2>/dev/null || falla "no se pudo generar una clave"
  entorno+=(-e JWT_SA_${n}_PRIVADA="$(cat "$d/$n")" -e JWT_SA_${n}_PUBLICA="$(openssl pkey -in "$d/$n" -pubout)")
done

podman run --rm --network "$red" "${entorno[@]}" -w /app/nucleo "$img" python manage.py migrate bitacora 0005 >"$d/previa" 2>&1 \
  || falla "migrar hasta bitacora.0005: $(tail -1 "$d/previa")"
sql "INSERT INTO pymes_pyme (nombre, limite_monto) VALUES ('Anterior', 1);
     INSERT INTO bitacora_entrada (actor_tipo, cuenta_servicio, accion, traza_id, referencia, creado, pyme_id)
     SELECT 'agente', 'SA-02', 'previa', '', '', now(), id FROM pymes_pyme WHERE nombre = 'Anterior';" >/dev/null || falla "no se pudieron sembrar datos previos"

podman run -d --name "$app" --network "$red" -p 127.0.0.1::10000 "${entorno[@]}" "$img" >/dev/null || falla "la imagen no arrancó"
url="http://$(podman port "$app" 10000)"
for _ in $(seq 90); do
  [ "$(podman inspect "$app" --format '{{.State.Status}}')" = running ] || { podman logs "$app" 2>&1 | grep -E 'Error:|Applying' | tail -3; falla "el contenedor se detuvo"; }
  curl -s -m 2 -o /dev/null "$url/api/v1/salud" && break; sleep 2  # NOSONAR: http local
done
for ruta in / /api/v1/salud; do
  [ "$(curl -s -m 10 -o /dev/null -w '%{http_code}' "$url$ruta")" = 200 ] || falla "$ruta no responde 200"  # NOSONAR: http local
  echo "OK     $ruta responde 200"
done

[ "$(sql "SELECT tipo FROM bitacora_entrada WHERE accion = 'previa'")" = agente ] || falla "la entrada previa no quedó clasificada"
echo "OK     las entradas anteriores quedaron clasificadas"
[ "$(sql "SELECT has_table_privilege('svc_django','bitacora_entrada','UPDATE, DELETE, TRUNCATE')")" = f ] || falla "svc_django puede alterar la bitácora"
[ "$(sql "SELECT string_agg(DISTINCT tgenabled::text, '') FROM pg_trigger WHERE tgname LIKE 'bitacora_sin_%'")" = O ] || falla "un disparador de la bitácora quedó inactivo"
echo "OK     la bitácora sigue siendo de solo inserción"
[ "$(sql "SELECT string_agg(email || ' ' || rol, ', ' ORDER BY rol) FROM cuentas_usuario WHERE is_active AND rol = 'R-05'")" = "admin@demo.fabpilot.mx R-05" ] || falla "el Administrador de la demo no es la única cuenta R-05"
echo "OK     admin@demo.fabpilot.mx es el único Administrador (ADR 0068)"
podman logs "$app" 2>&1 | grep -E '^(AVISO|CommandError)' || true

# Con clientes reales no hay DEMO_CLAVE: base nueva, ninguna cuenta ni dato de demostración, y los avisos se repiten sin reiniciar.
podman rm -f "$app" >/dev/null
podman exec "$bd" psql -U postgres -v ON_ERROR_STOP=1 -q -c "DROP DATABASE nucleo WITH (FORCE)" -c "CREATE DATABASE nucleo OWNER svc_django" \
  || falla "no se pudo vaciar la base"
sin_demo=(); for v in "${entorno[@]}"; do case "$v" in DEMO_CLAVE=*) unset 'sin_demo[-1]' ;; *) sin_demo+=("$v") ;; esac; done
podman run -d --name "$app" --network "$red" -p 127.0.0.1::10000 "${sin_demo[@]}" -e INTERVALO_AVISOS_SEGUNDOS=3 "$img" >/dev/null || falla "la imagen no arrancó sin demo"
url="http://$(podman port "$app" 10000)"
for _ in $(seq 90); do curl -s -m 2 -o /dev/null "$url/api/v1/salud" && break; sleep 2; done  # NOSONAR: http local
[ "$(sql "SELECT (SELECT count(*) FROM cuentas_usuario) + (SELECT count(*) FROM pymes_pyme)")" = 0 ] || falla "sin DEMO_CLAVE se sembraron datos"
echo "OK     sin DEMO_CLAVE no hay cuentas ni PYME de demostración"
sql "WITH p AS (INSERT INTO pymes_pyme (nombre, limite_monto) VALUES ('Cliente', 1) RETURNING id)
     INSERT INTO activos_maquina (pyme_id, nombre, marca, modelo, numero_serie, umbral, fecha_compra)
     SELECT id, 'Banda', '', '', '', 0.70, '2020-01-01' FROM p;" >/dev/null || falla "no se pudo registrar la máquina de prueba"
for _ in $(seq 20); do [ "$(sql "SELECT count(*) FROM notificaciones_notificacion")" = 1 ] && break; sleep 2; done
[ "$(sql "SELECT count(*) FROM notificaciones_notificacion")" = 1 ] || falla "el aviso no se generó sin reiniciar"
echo "OK     los avisos se generan sin reiniciar el servicio"

# DT-144: con las dos variables del despliegue, ese mismo arranque sin demo crea a su primer Administrador.
podman rm -f "$app" >/dev/null
podman run -d --name "$app" --network "$red" -p 127.0.0.1::10000 "${sin_demo[@]}" -e ADMIN_INICIAL_CORREO=duena@prueba.mx \
  -e ADMIN_INICIAL_CLAVE=Temporal-desechable-de-pruebas-1 "$img" >/dev/null || falla "la imagen no arrancó con el Administrador inicial"
url="http://$(podman port "$app" 10000)"
for _ in $(seq 90); do curl -s -m 2 -o /dev/null "$url/api/v1/salud" && break; sleep 2; done  # NOSONAR: http local
[ "$(sql "SELECT string_agg(email || ' ' || debe_cambiar_clave, ', ') FROM cuentas_usuario")" = "duena@prueba.mx true" ] || falla "no se creó el primer Administrador"
podman logs "$app" 2>&1 | grep -q 'Temporal-desechable' && falla "la clave inicial salió en los registros"
echo "OK     el primer Administrador nace de sus variables y la clave no sale en los registros"
