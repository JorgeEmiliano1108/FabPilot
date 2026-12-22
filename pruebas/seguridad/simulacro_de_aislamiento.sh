#!/bin/bash
# DT-42 (SI-06): simulacro del corte de una PYME con `infra/scripts/aislar-pyme.sh`, sobre una pila desechable con los mismos roles
# de PostgreSQL que producción (ni el núcleo ni C-06 son superusuario). Comprueba que la PYME afectada queda fuera, que la otra no
# se entera, y que al levantar el corte las sesiones viejas no reviven. No toca tu pila. Uso: pruebas/seguridad/simulacro_de_aislamiento.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"; red=fabpilot-simulacro; bdn=sim-pg-nucleo; bdt=sim-pg-telemetria; nuc=sim-django; tel=sim-telemetria
source "$raiz/infra/versiones.env"
d=$(mktemp -d); chmod 755 "$d"
limpiar(){ podman rm -f "$nuc" "$tel" "$bdn" "$bdt" >/dev/null 2>&1; podman network rm "$red" >/dev/null 2>&1; rm -rf "$d"; }
trap limpiar EXIT; podman rm -f "$nuc" "$tel" "$bdn" "$bdt" >/dev/null 2>&1; podman network rm "$red" >/dev/null 2>&1
printf 'solo-pruebas-svc' > "$d/pg_svc"; printf 'solo-pruebas-mig' > "$d/pg_mig"; printf 'solo-pruebas-super' > "$d/pg_super"; chmod 644 "$d"/pg_*
podman build -q -t localhost/fabpilot-nucleo:simulacro "$raiz/nucleo" >/dev/null || { echo "FALLA  no se pudo construir el núcleo"; exit 1; }
podman build -q -t localhost/fabpilot-ms-telemetria:simulacro "$raiz/servicios/ms-telemetria" >/dev/null || { echo "FALLA  no se pudo construir C-06"; exit 1; }
podman network create "$red" >/dev/null || exit 1

base(){ # contenedor, base, rol de servicio, rol de migraciones
  podman run -d --rm --name "$1" --network "$red" --tmpfs /var/lib/postgresql --security-opt label=disable \
    -v "$d/pg_svc:/run/secrets/pg_svc:ro" -v "$d/pg_mig:/run/secrets/pg_mig:ro" -v "$d/pg_super:/run/secrets/pg_super:ro" \
    -v "$raiz/infra/postgres/init-servicio.sh:/docker-entrypoint-initdb.d/10-init-servicio.sh:ro" \
    -e POSTGRES_PASSWORD_FILE=/run/secrets/pg_super -e DB_NAME="$2" -e SVC_ROLE="$3" -e MIG_ROLE="$4" "$POSTGRES_ALPINE" >/dev/null || return 1
  for _ in $(seq 60); do podman exec "$1" psql -U postgres -h 127.0.0.1 -d "$2" -tAc "select 1 from pg_roles where rolname='$4'" 2>/dev/null | grep -q 1 && return 0; sleep 1; done
  return 1
}
base "$bdn" nucleo svc_django migraciones_nucleo || { echo "FALLA  base del núcleo"; exit 1; }
base "$bdt" telemetria svc_telemetria migraciones_telemetria || { echo "FALLA  base de telemetría"; exit 1; }
sleep 2

dj=(--network "$red" -e DJANGO_SECRET_KEY=solo-para-el-simulacro-no-es-un-secreto-0123456789 -e DJANGO_ALLOWED_HOSTS=testserver -e DB_HOST="$bdn" -e DB_NAME=nucleo)
te=(--network "$red" -e DB_HOST="$bdt" -e DB_NAME=telemetria)
podman run --rm "${dj[@]}" -e DB_USER=migraciones_nucleo -e DB_PASSWORD=solo-pruebas-mig localhost/fabpilot-nucleo:simulacro python manage.py migrate --noinput >"$d/mig" 2>&1 || { echo "FALLA  migraciones del núcleo: $(tail -3 "$d/mig")"; exit 1; }
podman run --rm "${te[@]}" -e DB_USER=migraciones_telemetria -e DB_PASSWORD=solo-pruebas-mig localhost/fabpilot-ms-telemetria:simulacro alembic upgrade head >"$d/mig" 2>&1 || { echo "FALLA  migraciones de C-06: $(tail -3 "$d/mig")"; exit 1; }
podman run -d --rm --name "$nuc" "${dj[@]}" -e DB_USER=svc_django -e DB_PASSWORD=solo-pruebas-svc localhost/fabpilot-nucleo:simulacro sleep 600 >/dev/null || exit 1
podman run -d --rm --name "$tel" "${te[@]}" -e DB_USER=svc_telemetria -e DB_PASSWORD=solo-pruebas-svc localhost/fabpilot-ms-telemetria:simulacro sleep 600 >/dev/null || exit 1

# Siembra: dos PYMES con un administrador y un dispositivo cada una.
ids=$(podman exec "$nuc" python manage.py shell -v0 -c '
from aplicaciones.pymes.models import Pyme
from aplicaciones.cuentas.models import Usuario
for n in ("a", "b"):
    p = Pyme.objects.create(nombre="Simulacro " + n, limite_monto=1)
    Usuario.objects.create_user(n + "@simulacro.invalid", "clave-solo-del-simulacro-1", nombre=n, rol="R-04", pyme=p)
    print(p.pk, end=" ")
') || { echo "FALLA  siembra"; exit 1; }
read -r pa pb <<<"$ids"
ta=$(podman exec "$tel" python -m ms_telemetria.arranque.cli registrar-dispositivo --id sim-a --pyme "$pa" --maquina 1) || { echo "FALLA  alta de dispositivo"; exit 1; }
tb=$(podman exec "$tel" python -m ms_telemetria.arranque.cli registrar-dispositivo --id sim-b --pyme "$pb" --maquina 2) || { echo "FALLA  alta de dispositivo"; exit 1; }

# Los registros salen por la misma salida que la respuesta: solo interesa la línea marcada.
resultado(){ sed -n 's/^RES //p'; }
entrar(){ podman exec "$nuc" python manage.py shell -v0 -c "
from rest_framework.test import APIClient
r = APIClient().post('/api/v1/auth/token/', {'email': '$1@simulacro.invalid', 'password': 'clave-solo-del-simulacro-1'}, format='json', secure=True)
print('RES', r.status_code, r.json().get('access', '-'), r.json().get('refresh', '-'))
" | resultado; }
usar(){ podman exec -e A="$1" -e R="$2" "$nuc" python manage.py shell -v0 -c "
import os
from rest_framework.test import APIClient
c = APIClient(); c.credentials(HTTP_AUTHORIZATION='Bearer ' + os.environ['A'])
print('RES', c.get('/api/v1/auth/yo/', secure=True).status_code, APIClient().post('/api/v1/auth/refresh/', {'refresh': os.environ['R']}, format='json', secure=True).status_code)
" | resultado; }
enviar(){ podman exec -e T="$1" -e ID="$2" "$tel" python -c "
import os, datetime as dt
from fastapi import HTTPException
from sqlalchemy import create_engine
from ms_telemetria.adaptadores.salida import repositorios as r
from ms_telemetria.arranque.base_de_datos import url_base_de_datos
from ms_telemetria.dominio.casos_de_uso import RecibirLectura
from ms_telemetria.dominio.errores import DispositivoDesconocido
from ms_telemetria.dominio.modelos import LecturaEntrante
m = create_engine(url_base_de_datos())
recibir = RecibirLectura(r.RepositorioDispositivosSQL(m), r.RepositorioLecturasSQL(m), r.RegistroDeRechazosSQL(m))
try:
    recibir(os.environ['T'], LecturaEntrante(dispositivo_id=os.environ['ID'], marca_de_tiempo=dt.datetime.now(dt.timezone.utc), valores={'v': 1.0}))
    print('aceptada')
except DispositivoDesconocido:
    print('rechazada')
"; }

fallos=0
comprobar(){ if [ "$2" = "$3" ]; then echo "OK     $1"; else echo "FALLA  $1 (se esperaba «$3», hubo «$2»)"; fallos=$((fallos+1)); fi; }
read -r ea aa ra <<<"$(entrar a)"; read -r eb ab rb <<<"$(entrar b)"
comprobar "antes: entran las dos PYMES" "$ea $eb" "200 200"
comprobar "antes: los dos dispositivos envían" "$(enviar "$ta" sim-a) $(enviar "$tb" sim-b)" "aceptada aceptada"

export NUCLEO="$nuc" TELEMETRIA="$tel"
"$raiz/infra/scripts/aislar-pyme.sh" "$pa" >"$d/corte" 2>&1 || { echo "FALLA  aislar-pyme.sh: $(tail -3 "$d/corte")"; exit 1; }
comprobar "aislada: sin acceso ni refresco" "$(usar "$aa" "$ra")" "401 401"
comprobar "aislada: no puede volver a entrar" "$(entrar a | cut -d' ' -f1)" "401"
comprobar "aislada: su dispositivo queda fuera" "$(enviar "$ta" sim-a)" "rechazada"
comprobar "la otra PYME sigue igual (sesión)" "$(usar "$ab" "$rb")" "200 200"
comprobar "la otra PYME sigue igual (dispositivo)" "$(enviar "$tb" sim-b)" "aceptada"

"$raiz/infra/scripts/aislar-pyme.sh" "$pa" --levantar sim-a >"$d/corte" 2>&1 || { echo "FALLA  levantar: $(tail -3 "$d/corte")"; exit 1; }
comprobar "levantado: el refresh anterior no revive" "$(usar "$aa" "$ra" | cut -d' ' -f2)" "401"
comprobar "levantado: puede volver a entrar" "$(entrar a | cut -d' ' -f1)" "200"
comprobar "levantado: su dispositivo vuelve" "$(enviar "$ta" sim-a)" "aceptada"

[ "$fallos" -eq 0 ] && echo "simulacro de aislamiento: todo en orden" || { echo "simulacro de aislamiento: $fallos fallo(s)"; exit 1; }
