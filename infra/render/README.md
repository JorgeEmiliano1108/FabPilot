# Despliegue Render (demo)

`render.yaml` crea un Web Service Free y una Postgres Free. `Containerfile` empaqueta Django, C-05 y C-04 en un solo contenedor; C-06/C-08/C-09 quedan fuera (ADR 0040).

## Estado local

- El APK release **se compila con la URL del proxy**, nunca a mano: `pruebas/render/construir_apk.sh`.
  El script exige `API_URL` y verifica el artefacto con `pruebas/render/verificar_apk.sh`. Un APK sin
  `--dart-define=API_URL` arranca pero falla en el acceso sin emitir ninguna petición (2026-12-06).
- Firma verificada: `CN=FabPilot Dev`. Sin cadena `10.42.0.1`.
- Trust anchors: ISRG Root X1 (Let's Encrypt) y GTS Root R4 (Google Trust Services). Sin cleartext.
- **No desplegado**: esta máquina no tiene Render CLI ni credenciales.

## Pasos de despliegue

1. Crear cuenta en Render y conectar el repo.
2. Crear Blueprint desde `infra/render/render.yaml`.
3. Llenar secretos (`sync: false`) en el dashboard:
   - `DJANGO_SECRET_KEY` la genera el Blueprint (`generateValue: true`); no se escribe a mano. Si ya existe, no se cambia. `DATABASE_URL` la inyecta el blueprint con `fromDatabase`.
   - El host público lo toma Django de `RENDER_EXTERNAL_HOSTNAME`, que Render asigna solo. Si el servicio cambia de nombre o se recrea, no hay que tocar `DJANGO_ALLOWED_HOSTS`. La app móvil compila su `API_URL`: debe apuntar al subdominio vigente.
   - **Tras un Blueprint Sync**, revisar que `DATABASE_URL` apunte a la base vigente y que `DEMO_CLAVE` siga puesta. Un servicio sin `DJANGO_SECRET_KEY` no arranca (`Falta la variable de entorno DJANGO_SECRET_KEY`).
   - **Vencimiento de la base gratuita:** Render la da de baja a los 30 días y no hace copias. Para conservar datos, `pg_dump` semanal desde un equipo propio y, al vencer, base nueva y su `DATABASE_URL` (ver el diagnóstico de 2026-12-27).
   - `DEMO_CLAVE`: contraseña para los usuarios de demo `tecnico@demo.fabpilot.mx` (R-04) y `admin@demo.fabpilot.mx` (R-05, Administrador). Sin este valor no se siembra nada. **Solo se aplica al crear las cuentas:** cambiarlo después no cambia ninguna contraseña. Para recuperar el acceso o rotarla, pon `DEMO_CLAVE` nueva y `DEMO_RESTABLECER_CLAVE=true`, despliega, comprueba el acceso y quita la segunda (mientras siga puesta, cada arranque la restablece y avisa en el registro). `SIMULAR_DEMO=true` dispara además el sembrador de 24 lecturas dentro del contenedor. **Rotación:** el valor vive solo en el dashboard de Render y se pasa a las pruebas como `FABPILOT_CLAVE` por entorno. El antiguo `pruebas/e2e/.clave.local` estaba versionado: se retiró del índice y se ignora; no se reintroduzca.
   - `ADMIN_INICIAL_CORREO` y `ADMIN_INICIAL_CLAVE` (despliegue con clientes, sin demo): crean el primer Administrador si no hay ninguno. La clave (12 caracteres o más) es temporal: al entrar se exige cambiarla. Después conviene borrar las dos variables. Si no sirven, el arranque falla y lo dice sin mostrar la clave.
   - `JWT_SA_01_PUBLICA`, `JWT_SA_02_PUBLICA`, `JWT_SA_03_PUBLICA`.
   - `JWT_SA_01_PRIVADA`, `JWT_SA_02_PRIVADA`, `JWT_SA_03_PRIVADA`.
   - `NIM_API_KEY` **rotada** (la anterior apareció en un canal de chat).
4. Esperar a que el health check `/api/v1/salud` dé 200. El arranque en frío puede tardar ~1 min.
5. Verificar TLS y el endpoint público:
   ```bash
   infra/render/verificar.sh https://<subdominio>.onrender.com
   ```
   El script comprueba `estado=ok` en `/api/v1/salud`. No consulta `/salud`: esa ruta es del proxy C-02 y no existe en el contenedor de Render.
6. Si el nombre `fabpilot-demo` está ocupado, Render asignará otro subdominio. Recompilar la APK con el `API_URL` real:
   ```bash
   cp app/android/key.properties.example app/android/key.properties  # fuera del repo; rellenar una vez
   cd app
   flutter build apk --release --dart-define=API_URL=https://<subdominio>.onrender.com
   ```
7. Distribuir una sola APK. Cada tester usa su propio internet; sin hotspot, sin ADB.

## Probar el arranque antes de subir

Render da un solo usuario de base, `svc_django`, que migra y además atiende. Una migración que modifique datos de una tabla a la que ese
usuario renunció falla solo ahí. `pruebas/render/arranque_como_render.sh` lo reproduce y corre en el CI.

**Arranque con los límites del plan gratuito** (medido el 2026-12-26 en local, 0,1 CPU y 512 MB): `salud` respondió a los 136 s; pico de
memoria de 484 MiB de 512, sin cierres por memoria. Queda poco margen para añadir procesos. El despliegue de `26f15ee` figuró como fallido
ese día tras 18 min, sin cambios de código respecto al anterior; su causa no está confirmada.

## Leer los registros de un despliegue

`infra/render/registros.py` muestra el estado y las últimas 100 líneas del último despliegue, con los secretos ocultos. Necesita una clave
de la API **de solo lectura** en `~/.config/fabpilot/render_api_key` (`chmod 600`), fuera del repositorio. No va en el CI: el repositorio es
público. Sus pruebas: `python3 pruebas/render/registros_prueba.py`.

## Secretos

Nunca meter llaves en el YAML. Render las inyecta como variables de entorno. Los pares Ed25519 se generan con el pipeline de seguridad del repo. C-05 necesita `JWT_SA_01_PRIVADA` para llamar a C-04.

`NIM_API_KEY` es la excepción de forma: Render no ofrece secretos montados como archivo (ADR 0028 describe el montaje Podman). Desde WP-07, `entrypoint.sh` **no la escribe en `/tmp`**: la entrega a C-04 por un pipe en memoria (`NIM_API_KEY_FILE=/dev/stdin`) y borra la variable antes de hacer `fork`, así que el proceso hijo no la hereda. El código sigue leyendo por el helper `_FILE`. La rotación en el proveedor y en el dashboard sigue siendo **HITL de Seguridad** (DT-83).

### Alcance de la evidencia de demostración

El sembrador (`infra/scripts/sembrar-demo.sh`) necesita alcanzar C-04 en `127.0.0.1:8002`, que **no es público** en Render. Por eso la ruta completa *riesgo → Alerta → Diagnóstico* se verifica en local con el contenedor de Render (los tres procesos en el mismo host):

```bash
JWT_SA_01_PRIVADA="$(cat /ruta/privada-sa01.pem)" \
JWT_SA_03_PRIVADA="$(cat /ruta/privada-sa03.pem)" \
FABPILOT_DESTINO=local infra/scripts/sembrar-demo.sh --semilla 42
```

Si falta alguna privada, el sembrador termina con código distinto de 0 en vez de imprimir `(sin alerta)`: la verificación no da un falso verde.

### Bucle local verificado (2026-11-27)

Construcción y arranque de los tres procesos en un solo contenedor:

```bash
podman build -f infra/render/Containerfile -t fabpilot-render:dev .
podman network create fabpilot-render-demo
podman run -d --name render-db-demo --network fabpilot-render-demo \
  -e POSTGRES_PASSWORD=solo-pruebas docker.io/library/postgres:18-alpine
# crear la BD "nucleo" y una PYME id=1 con Máquina id=7 antes de sembrar
podman run -d --name render-demo --network fabpilot-render-demo -p 10000:10000 \
  -e DJANGO_SECRET_KEY=... -e DB_HOST=render-db-demo -e DB_USER=postgres -e DB_PASSWORD=... \
  -e JWT_SA_01_PUBLICA=... -e JWT_SA_01_PRIVADA=... -e NIM_API_KEY=... \
  localhost/fabpilot-render:dev
```

Comprobaciones: `curl http://127.0.0.1:10000/api/v1/salud` → `{"estado":"ok"}`; `/salud` → 404 (esperado); los dos uvicorn responden `/v1/salud` en `127.0.0.1:8001/8002`. El sembrador dentro del contenedor imprimió `alerta_id=1` y `diagnostico_id=<traza>`, y una segunda ejecución en la misma ventana no duplicó la Alerta. `Containerfile` enlaza las rutas originales de los venvs porque los scripts `gunicorn`/`uvicorn` llevan ese shebang; `.dockerignore` evita copiar los `.venv` locales.

Contra la demo desplegada solo se puede comprobar salud TLS y, si se ejecuta dentro del contenedor, la siembra completa. Render Free no tiene SSH; no se afirma que el sembrador pueda ejecutarse contra el subdominio público (ADR 0035: no_verificables).

## TLS y app

Render termina TLS en `*.onrender.com`. Cadenas observadas:

- `*.onrender.com` → Let's Encrypt `YR1` → `ISRG Root X1`.
- `onrender.com` → Google Trust Services `WE1` → `GTS Root R4`.

La app fija esas dos roots y no confía en el almacén del sistema. Sin URL editable, sin cleartext.

## Arranque

`entrypoint.sh` ejecuta `manage.py preparar_arranque` (migraciones, demo y notificaciones de mantenimiento en un solo proceso) y levanta:

- gunicorn (Django) en `$PORT`, con una línea JSON por petición que incluye `duracion_ms`.
- C-04 en `127.0.0.1:8002`, cuando el núcleo ya responde.
- C-05 en `127.0.0.1:8001` solo con `PREDICCION_EN_RENDER=true`. Apagado por omisión: allí no recibe Lecturas ni ejecuta su lote.
  Sin C-05 el panel de componentes muestra Predicción «sin datos» y un diagnóstico pedido a mano no podría consultar el riesgo.

Solo gunicorn escucha en público. El rendimiento con los límites del plan se mide con `pruebas/render/rendimiento.sh`.

## Límites

Plan Free = 0.1 CPU / 512 MB. Un worker gunicorn. Sin SSH. DB Free expira 30 días después de creada. Si el servicio duerme tras 15 min, la primera petición tarda ~1 min; mantener ping a `/api/v1/salud`.

La app tolera ese arranque: ante el primer timeout (10 s) reintenta una vez con 90 s de margen y dice «El servidor está despertando» en vez de «No hay conexión» (`app/lib/nucleo/red/cliente_api.dart`, ADR 0040). Los fallos de red, timeout y TLS se clasifican por separado; `FalloDeRed` es la interfaz común para quien solo debe fallar cerrado. `pruebas/render/ui_telefono.sh` precalienta con `curl -m 180` y por eso **no cubre** el arranque en frío; usa `pruebas/render/ui_telefono_frio.sh` para reproducirlo en el teléfono.
