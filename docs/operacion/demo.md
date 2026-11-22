# Demo del piloto con datos falsos

Runbook de la demo consultable de FabPilot (P1 a P6). **No usa datos de ninguna PYME real**: el servidor aplica `sembrar_demo`, que crea una PYME ficticia, sus usuarios y su operación. El objetivo es enseñar el flujo completo con el servidor real y la app real, sin abrir la puerta de datos reales (D-30/D-35).

## Alcance

| Pantalla | Qué se puede hacer en la demo |
|---|---|
| P1 · Acceso | Entrar con las cuentas de demostración |
| P2 · Máquinas | Ver el nivel de riesgo, filtrar y abrir la alerta o el detalle de la máquina |
| P3 · Paros | Consultar paros, incluido el que está abierto |
| P4 · Alerta | Ver diagnóstico, evidencia, repuesto sugerido y el enlace al borrador |
| P5 · Borradores | Consultar, **Aprobar** (con confirmación) y Rechazar |
| P6 · Tablero | Ver los indicadores del mes y la tendencia |

Fuera de la demo: P7 (notificaciones), P8 (importación CSV), registro y cierre de paros, sincronización sin conexión, IA real y notificaciones. Las pantallas cortadas conservan su mensaje de «en construcción» o no se alcanzan desde la navegación.

## Datos sembrados

| Dato | Valor |
|---|---|
| PYME | Metalmecánica del Bajío S.A. de C.V. |
| Usuarios | `laura.rios@demo.mx` (Administrador), `marco.diaz@demo.mx` (Técnico), `ivan.soto@demo.mx` (Administrador) |
| Contraseña | `DemoFabPilot2026!` |
| Máquinas | Torno CNC 03, Prensa hidráulica 02, Fresadora 05 |
| Contenido | 4 alertas, 4 diagnósticos (3 completos y 1 sin evidencia), 4 repuestos, 7 paros (1 planificado) y 4 borradores (2 pendientes, 2 aprobados) |

La semilla es **idempotente**: ejecutarla dos veces no duplica filas. `--reset` borra primero los datos de la PYME de demostración y luego vuelve a sembrar; no toca otras PYME.

Regla de riesgo de la demo (DU-4 sigue abierta): `puntaje >= umbral` es **Alto**; `puntaje >= 0.72 × umbral` es **Medio**; el resto es **Bajo**. Vive en un solo lugar (`app/lib/ui/organismos/tarjeta_de_maquina.dart`) para poder cambiarla sin tocar las pantallas.

## Aplicar en local (pila de desarrollo)

1. Construir la imagen y migrar. Las migraciones nuevas son `activos.0002`, `alertas.0001` y `ordenes.0002`.

   ```bash
   infra/scripts/construir.sh nucleo
   infra/scripts/migrar-nucleo.sh
   ```

2. Sembrar la demo con el usuario de migraciones (es el que puede escribir; `svc_django` no borra):

   ```bash
   podman run --rm --network datos-nucleo --read-only --cap-drop=ALL \
     --security-opt no-new-privileges --tmpfs /tmp --tmpfs /run/secrets \
     --secret django_secret_key,target=/run/secrets/django_secret_key \
     --secret pg_nucleo_mig,target=/run/secrets/db_password \
     -e DJANGO_SECRET_KEY_FILE=/run/secrets/django_secret_key \
     -e DB_HOST=postgres-nucleo -e DB_NAME=nucleo \
     -e DB_USER=migraciones_nucleo -e DB_PASSWORD_FILE=/run/secrets/db_password \
     localhost/fabpilot-nucleo:dev python manage.py sembrar_demo
   ```

   Para volver a empezar: añadir `--reset` al final del comando.

3. Reiniciar la app y entrar con `laura.rios@demo.mx` / `DemoFabPilot2026!`. La app apunta al proxy con `--dart-define=API_URL=https://<proxy>:8443`; desde el emulador de Android, `https://10.0.2.2:8443`.

4. Comprobar la API (sustituir el token):

   ```bash
   curl -k -H "Authorization: Bearer $TOKEN" https://localhost:8443/api/v1/maquinas/
   curl -k -H "Authorization: Bearer $TOKEN" https://localhost:8443/api/v1/paros/
   curl -k -H "Authorization: Bearer $TOKEN" https://localhost:8443/api/v1/alertas/1/
   curl -k -H "Authorization: Bearer $TOKEN" https://localhost:8443/api/v1/borradores/
   curl -k -H "Authorization: Bearer $TOKEN" https://localhost:8443/api/v1/tablero/
   ```

## Guion de la demo (5 minutos)

1. **P1.** Entrar como Laura (Administrador). La app abre en Máquinas.
2. **P2.** El Torno CNC 03 aparece primero: riesgo Alto (0.82 contra umbral 0.70). Probar el filtro «Medio» y volver a «Todos»; abrir una máquina sin alerta para ver sus últimos paros.
3. **P4.** Abrir el Torno CNC 03. Señalar: causa probable en una frase, la evidencia «Lectura L-20481», el repuesto sugerido con su monto y el aviso de que nada se ha comprado.
4. **P5.** «Ver borrador de orden» → Aprobar → confirmar. El aviso dice «Borrador aprobado». Cerrar sesión y entrar como Marco (Técnico): la barra inferior no ofrece Borradores y P4 no muestra acciones de decisión.
5. **P6.** Entrar como Laura → Tablero. Horas de paro no planificado, MTBF, MTTR, disponibilidad y tendencia. Cambiar de máquina y de mes; si un mes no tiene datos, la pantalla dice «Sin datos suficientes para este mes», no ceros.

## Límites y pendientes

- La semilla **no se ha aplicado a la pila viva**: requiere confirmación escrita del responsable y seguir `docs/arquitectura/devops.md` §4.1 (respaldo, etiqueta de retroceso, migración y aceptación).
- No se abren D-30/D-35 ni `pruebas/datos_reales/puerta.sh`; la demo no justifica datos reales.
- No hay IA real: los diagnósticos y borradores vienen sembrados. La pantalla de P4 identifica el diagnóstico como generado por un asistente.
- La aprobación de P5 es funcional contra el servidor, pero la demo no dispara compras ni notificaciones.
- El rol R-04 no ve acciones de decisión (la guarda de la app solo oculta; Django vuelve a decidir en cada petición).
- El tablero calcula con los datos sembrados; sin paros en el mes devuelve `sin_datos=true` y `null`, nunca ceros engañosos.

## Registro de aplicación de seguridad (2026-11-22)

- **S-3 / DT-45**: Ed25519 aplicado a la pila viva; 7 contenedores healthy; `falsificacion_jwt.sh` en verde.
- **S-7 / DT-64…67**: misma ventana, con respaldo cifrado y retroceso etiquetado `:previo-s7` (no usado). Verificado en vivo: `count=3` y `page_size=2` en `/maquinas/` (paginación), TLS 200, `stat` de secretos `400`, `montajes_de_claves.sh`, `modo_de_produccion.sh` y `p_s12_contenedores.sh` en verde.

## Registro de aplicación de S-8 (2026-11-22)

Misma ventana con respaldo cifrado y retroceso `:previo-s8` (no usado). Migración `telemetria.0002` aplicada; ms-telemetria y ms-agentes reiniciados. Verificado en vivo: 5 tokens inválidos → **una** fila en `rechazo_agregado` con `conteo=5` (antes 5 filas), `aislamiento_bd.sh` en verde (sin UPDATE sobre lectura/rechazo), login y 5 endpoints con sesión real (200), 7 contenedores healthy.

## Registro de DT-68 (2026-11-22)

Misma ventana con respaldo y retroceso `:previo-s8`. Migración `telemetria.0003` aplicada; el simulador genera `uuid_cliente` por lectura. Verificado en vivo: reenviar la misma lectura no crea fila nueva (`.count()` igual) y un cuerpo sin `uuid_cliente` da 422.
