#!/bin/bash
# Las tablas que crean las migraciones funcionan con el privilegio mínimo de svc_django (Matriz §6.2; PL-08, PL-09).
# Levanta un PostgreSQL desechable con el MISMO script de roles que producción (infra/postgres/init-servicio.sh), migra como
# migraciones_nucleo con la imagen del núcleo y ejercita, conectado como svc_django (solo SELECT, INSERT y UPDATE), el acceso, el
# bloqueo por intentos, la rotación del refresh y el cierre de sesión. Las pruebas de pytest corren como superusuario y no ven esto.
# No toca tu pila: red, contenedores y contraseñas propios y desechables. Uso: pruebas/seguridad/roles_y_migraciones.sh
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"; red=fabpilot-prueba-roles; bd=pg-prueba-roles; img=localhost/fabpilot-nucleo:roles
source "$raiz/infra/versiones.env"  # DT-77: digest único
d=$(mktemp -d); chmod 755 "$d"; trap 'podman rm -f "$bd" >/dev/null 2>&1; podman network rm "$red" >/dev/null 2>&1; rm -rf "$d"' EXIT
podman rm -f "$bd" >/dev/null 2>&1; podman network rm "$red" >/dev/null 2>&1
printf 'solo-pruebas-svc' > "$d/pg_svc"; printf 'solo-pruebas-mig' > "$d/pg_mig"; printf 'solo-pruebas-super' > "$d/pg_super"; chmod 644 "$d"/pg_*
podman build -q -t "$img" "$raiz/nucleo" >/dev/null || { echo "FALLA  no se pudo construir el núcleo"; exit 1; }
podman network create "$red" >/dev/null || exit 1
podman run -d --rm --name "$bd" --network "$red" --tmpfs /var/lib/postgresql --security-opt label=disable \
  -v "$d/pg_svc:/run/secrets/pg_svc:ro" -v "$d/pg_mig:/run/secrets/pg_mig:ro" -v "$d/pg_super:/run/secrets/pg_super:ro" \
  -v "$raiz/infra/postgres/init-servicio.sh:/docker-entrypoint-initdb.d/10-init-servicio.sh:ro" \
  -e POSTGRES_PASSWORD_FILE=/run/secrets/pg_super -e DB_NAME=nucleo -e SVC_ROLE=svc_django -e MIG_ROLE=migraciones_nucleo \
  "$POSTGRES_ALPINE" >/dev/null || exit 1
for _ in $(seq 60); do podman exec "$bd" pg_isready -U postgres -h 127.0.0.1 -d nucleo >/dev/null 2>&1 && podman exec "$bd" psql -U postgres -d nucleo -tAc "select 1 from pg_roles where rolname='svc_django'" 2>/dev/null | grep -q 1 && break; sleep 1; done
sleep 2
django(){ local u=$1 p=$2; shift 2   # el resto son opciones de podman, la imagen y el comando
  podman run --rm --network "$red" --security-opt label=disable -e DJANGO_SECRET_KEY=solo-pruebas -e DB_HOST="$bd" -e DB_NAME=nucleo \
  -e DB_USER="$u" -e DB_PASSWORD="$p" "$@"; }
echo "--- migraciones como migraciones_nucleo"
django migraciones_nucleo solo-pruebas-mig "$img" python manage.py migrate --noinput >/dev/null 2>"$d/mig.err" && echo "OK     las migraciones se aplican con el rol de migraciones" || { echo "FALLA  migrate: $(tail -2 "$d/mig.err")"; exit 1; }
echo "--- revertir y volver a aplicar las migraciones de órdenes y bitácora (PL-12)"
django migraciones_nucleo solo-pruebas-mig "$img" sh -c 'python manage.py migrate ordenes zero && python manage.py migrate bitacora 0003 && python manage.py migrate' >/dev/null 2>"$d/rev.err" \
  && echo "OK     las migraciones de órdenes y bitácora se revierten y se vuelven a aplicar" || { echo "FALLA  revertir y reaplicar: $(tail -2 "$d/rev.err")"; exit 1; }
echo "--- ejercicio como svc_django (SELECT, INSERT y UPDATE)"
cat > "$d/ejercicio.py" <<'PY'
import sys
from decimal import Decimal
from django.test.utils import setup_test_environment
from rest_framework.test import APIClient
setup_test_environment()
from aplicaciones.cuentas.models import Usuario
from aplicaciones.pymes.models import Pyme
fallos = 0
def comprobar(descripcion, obtenido, esperado):
    global fallos
    if obtenido == esperado: print(f"OK     {descripcion}: {obtenido}")
    else: fallos += 1; print(f"FALLA  {descripcion}: {obtenido} (se esperaba {esperado})")
import secrets
CLAVE = secrets.token_urlsafe(24)   # generada en cada ejecución: ninguna contraseña fija, ni siquiera de prueba
pyme = Pyme.objects.create(nombre="PYME de prueba de roles", limite_monto=Decimal("1000.00"))
Usuario.objects.create_user("uno@prueba.mx", CLAVE, nombre="Uno", rol="R-04", pyme=pyme)
Usuario.objects.create_user("dos@prueba.mx", CLAVE, nombre="Dos", rol="R-04", pyme=pyme)
c = APIClient()
post = lambda url, datos: c.post(url, datos, format="json")
comprobar("PL-08: 5 accesos fallidos", [post("/api/v1/auth/token/", {"email": "uno@prueba.mx", "password": "mal"}).status_code for _ in range(5)], [401] * 5)
comprobar("PL-08: el sexto se bloquea (INSERT y UPDATE en cuentas_intento_acceso)", post("/api/v1/auth/token/", {"email": "uno@prueba.mx", "password": "mal"}).status_code, 429)
r = post("/api/v1/auth/token/", {"email": "dos@prueba.mx", "password": CLAVE})
comprobar("PL-09: acceso correcto (INSERT en token_blacklist_outstandingtoken)", r.status_code, 200)
refresh = r.json()["refresh"]
r2 = post("/api/v1/auth/refresh/", {"refresh": refresh})
comprobar("PL-09: refresco rota (INSERT en token_blacklist_blacklistedtoken)", r2.status_code, 200)
comprobar("PL-09: el refresh usado no se reutiliza", post("/api/v1/auth/refresh/", {"refresh": refresh}).status_code, 401)
comprobar("PL-09: cierre de sesión", post("/api/v1/auth/logout/", {"refresh": r2.json()["refresh"]}).status_code, 200)
from django.db import connection, DatabaseError, transaction
def puede_borrar(tabla):
    try:
        with transaction.atomic(), connection.cursor() as cur: cur.execute(f"delete from {tabla}")
        return "permitido"
    except DatabaseError: return "denegado"
comprobar("svc_django NO puede borrar (por eso flushexpiredtokens no corre con este rol)", puede_borrar("cuentas_intento_acceso"), "denegado")
import time
from aplicaciones.internos.replay import consumir
comprobar("DT-97: svc_django consume un jti (INSERT en internos_jti_consumido) y rechaza su reenvío", (consumir("jti-de-roles", int(time.time()) + 300), consumir("jti-de-roles", int(time.time()) + 300)), (True, False))
comprobar("DT-97: svc_django NO puede borrar jti (la purga es de depurar_jti con el rol de migraciones)", puede_borrar("internos_jti_consumido"), "denegado")
from aplicaciones.activos.models import Maquina
from aplicaciones.bitacora.models import Entrada
from aplicaciones.ordenes.models import Aprobacion, Borrador
maquina = Maquina.objects.create(pyme=pyme, nombre="Torno de prueba de roles", umbral=Decimal("0.70"))
borrador = Borrador.objects.create(pyme=pyme, maquina=maquina, descripcion="Rodamiento 6204", cantidad=1, monto=Decimal("100.00"),
                                   creado_por_tipo="cuenta_de_servicio", creado_por="SA-02")
borrador.estado = "aprobado"; borrador.save()
Aprobacion.objects.create(borrador=borrador, pyme=pyme, resultado="aprobado", creado_por_tipo="persona", creado_por="1")
Entrada.objects.create(pyme=pyme, actor_tipo="persona", accion="aprobar borrador", referencia=f"borrador:{borrador.pk}")
comprobar("PL-12: svc_django crea un borrador, cambia su estado (UPDATE), registra la decisión y la entrada de bitácora con su referencia",
          (Borrador.objects.de(pyme).get(pk=borrador.pk).estado, Entrada.objects.de(pyme).filter(referencia=f"borrador:{borrador.pk}").count()), ("aprobado", 1))
comprobar("svc_django NO puede borrar borradores ni decisiones", (puede_borrar("ordenes_aprobacion"), puede_borrar("ordenes_borrador")), ("denegado", "denegado"))
# PL-13: decidir por HTTP exige SELECT ... FOR UPDATE, que PostgreSQL permite solo con el privilegio UPDATE: con svc_django ha de funcionar.
from nucleo_comun.roles import Rol
jefe = Usuario.objects.create_user("jefe@prueba.mx", CLAVE, nombre="Administrador", rol=Rol.ADMIN, pyme=pyme)
pendiente = Borrador.objects.create(pyme=pyme, maquina=maquina, descripcion="Banda", cantidad=1, monto=Decimal("50.00"),
                                    creado_por_tipo="cuenta_de_servicio", creado_por="SA-02")
c2 = APIClient()
c2.credentials(HTTP_AUTHORIZATION="Bearer " + post("/api/v1/auth/token/", {"email": "jefe@prueba.mx", "password": CLAVE}).json()["access"])
comprobar("PL-13: el administrador aprueba un borrador por HTTP con svc_django (SELECT FOR UPDATE, UPDATE, INSERT)", c2.post(f"/api/v1/borradores/{pendiente.pk}/aprobar/", {}, format="json").status_code, 200)
comprobar("PL-13: una segunda decisión sobre el mismo borrador da 409", c2.post(f"/api/v1/borradores/{pendiente.pk}/rechazar/", {}, format="json").status_code, 409)
comprobar("PL-13: la decisión dejó su entrada de bitácora", Entrada.objects.de(pyme).filter(referencia=f"borrador:{pendiente.pk}").count(), 1)
import io
from django.core.management import call_command
_sal = io.StringIO(); call_command("verificar_esquema", stdout=_sal)
comprobar("DT-113: el esquema migrado coincide con los modelos, leído como svc_django", _sal.getvalue().strip(), "esquema: todo en orden")
# DT-118: los endpoints internos que ESCRIBEN corren como svc_django (SELECT, INSERT y UPDATE). pytest los ejercita como superusuario y no ve un permiso que falte (DT-115).
import jwt, uuid
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from django.conf import settings
claves = {c: Ed25519PrivateKey.generate() for c in ("SA-02", "SA-03")}   # en memoria: ningún PEM se escribe
settings.CLAVES_SERVICIO = {c: k.public_key() for c, k in claves.items()}
def servicio(cuenta, alcance):
    ahora = int(time.time())
    t = jwt.encode({"sub": cuenta, "scope": alcance, "pyme": pyme.pk, "iat": ahora, "exp": ahora + 300, "aud": "nucleo", "iss": "fabpilot", "jti": uuid.uuid4().hex},
                   claves[cuenta], algorithm="EdDSA", headers={"kid": cuenta})
    cli = APIClient(); cli.credentials(HTTP_AUTHORIZATION=f"Bearer {t}"); return cli
from aplicaciones.componentes.models import Repuesto
maq2 = Maquina.objects.create(pyme=pyme, nombre="Prensa de prueba de roles", umbral=Decimal("0.70"))
r = servicio("SA-03", "alertas:crear").post("/api/interno/v1/alertas/", {"maquina_id": maq2.pk, "puntaje": "0.90", "umbral": "0.70"}, format="json")
comprobar("DT-118: C-05 crea la alerta con svc_django (INSERT en alertas, diagnóstico y notificación)", r.status_code, 201)
alerta_id = r.json().get("alerta_id") or r.json().get("id")
r = servicio("SA-02", "diagnosticos:crear").post("/api/interno/v1/diagnosticos/reclamar/", {}, format="json")
comprobar("DT-118: C-04 reclama el diagnóstico pendiente (UPDATE)", r.status_code, 200)
r = servicio("SA-02", "diagnosticos:crear").post("/api/interno/v1/diagnosticos/progreso/", {"alerta_id": alerta_id, "maquina_id": maq2.pk, "traza_id": "t" * 32, "etapa": "leyendo_datos"}, format="json")
comprobar("DT-118: C-04 informa la etapa (UPDATE)", r.status_code, 200)
cuerpo = {"alerta_id": alerta_id, "maquina_id": maq2.pk, "estado": "completo", "causa_probable": "Rodamiento desgastado", "traza_id": "t" * 32,
          "evidencia": [{"referencia": "L-20481", "tipo": "lectura", "resumen": "Temperatura 82 °C"}]}
r = servicio("SA-02", "diagnosticos:crear").post("/api/interno/v1/diagnosticos/", cuerpo, format="json")
comprobar("DT-118/DT-115: el resultado final sustituye al placeholder sin DELETE (UPDATE e INSERT de evidencia)", r.status_code, 201)
repuesto_id = Repuesto.objects.create(pyme=pyme, nombre="Rodamiento 6204", precio=Decimal("100.00"), activo=True).pk
borrador = {"alerta_id": alerta_id, "repuesto_id": repuesto_id, "cantidad": 1, "traza_id": "t" * 32}
comprobar("DT-118: C-04 crea el borrador con svc_django (INSERT en borrador y bitácora)", servicio("SA-02", "borradores:crear").post("/api/interno/v1/borradores/", borrador, format="json").status_code, 201)
comprobar("DT-118/DT-116: un segundo borrador de la misma alerta da 409", servicio("SA-02", "borradores:crear").post("/api/interno/v1/borradores/", borrador, format="json").status_code, 409)
print("roles y migraciones: todo en orden" if fallos == 0 else f"roles y migraciones: {fallos} fallo(s)")
sys.exit(1 if fallos else 0)
PY
django svc_django solo-pruebas-svc -v "$d/ejercicio.py:/ejercicio.py:ro" "$img" python manage.py shell -c "exec(open('/ejercicio.py').read())" || exit 1
echo "--- purga de mantenimiento como migraciones_nucleo (infra/scripts/limpiar-tokens.sh)"
django migraciones_nucleo solo-pruebas-mig "$img" sh -c 'python manage.py flushexpiredtokens && python manage.py depurar_jti' >"$d/purga.out" 2>&1 \
  && echo "OK     flushexpiredtokens y depurar_jti corren con el rol de migraciones: $(tail -1 "$d/purga.out")" || { echo "FALLA  purga: $(tail -2 "$d/purga.out")"; exit 1; }
