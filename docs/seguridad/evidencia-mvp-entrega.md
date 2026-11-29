# Evidencia de entrega MVP — 27-nov-2026

Estado: **funcionalidad verificada desde el teléfono contra Render y APK pública compilada**. La primera versión quedó desplegada el 27-nov; el 29-nov se verificó el recorrido desde la app y el 30-nov se publica la rama con el cierre de Paro y los arreglos de UX. No hay Render CLI ni credenciales en esta máquina: el despliegue se dispara con `git push` a `main`.

## Alcance entregado (Matriz §9.5)

- Técnico R-04: login, Máquinas con nivel de riesgo, Alerta con diagnóstico, Paros online, Bitácora con nota técnica, Historial, Informe Markdown. Navegación: 5 destinos, inicia en Paros.
- Admin R-01: todo lo anterior + alta de máquinas, Borradores (aprobar/rechazar), Componentes (crear/desactivar), bitácora leída, import CSV en backend.
- Notificaciones in-app: campana con lista real, badge con `/sin-leer/`, marcar como leída. Sin push FCM.
- Mantenimiento sugerido: `ServicioDeMantenimiento` con regla por `fecha_compra`/último paro planificado y nivel de riesgo; comando idempotente.
- Riesgo → alerta → diagnóstico: `EvaluarLote` reutiliza el modelo, dedupe por ventana, dispatcher a C-04 con SA-01, falla cerrado.
- Sembrador reproducible: 24 lecturas deterministas, IDs imprimibles, sin secretos en salida.

## Suite completa

| Comando | Resultado |
|---|---|
| `pruebas/ejecutar_nucleo.sh -x -q` | 486 passed (29-nov; incluye cierre y corrección de paros, nombre de máquina en la Alerta y `sin_dato`) |
| `pruebas/ejecutar_servicio.sh ms-prediccion` | 103 passed |
| `pruebas/ejecutar_servicio.sh ms-agentes` | 161 passed |
| `pruebas/ejecutar_servicio.sh ms-telemetria` | 102 passed |
| `flutter analyze` | limpio |
| `flutter test` | 197 passed (29-nov; cierre de paro, confirmaciones, estados neutrales, navegación 5/3 y nombre de máquina en la Alerta) |
| `flutter test test/funciones/usabilidad_componentes_test.dart` | 11 passed |
| `flutter build apk --release --dart-define=API_URL=https://fabpilot-demo.onrender.com` | OK, 62.2 MB |
| `apksigner verify --print-certs` | `CN=FabPilot Dev`, firma OK |
| `strings app-release.apk` | contiene `onrender`, sin `10.42.0.1` |
| `pruebas/ejecutar_arquitectura.sh` | 4 contratos kept, 0 broken |
| `pruebas/contratos_congelados.sh` | 4 contratos sin deriva |
| `pruebas/permisos/generar_matriz_de_acceso.py --comprobar` | OK: 20 acciones, coincide con Matriz §6.1 |
| `bash -n infra/scripts/sembrar-demo.sh` | OK |

## E2E de entrega

| Comando | Resultado |
|---|---|
| `pruebas/ejecutar_nucleo.sh -q tests/test_e2e_recorrido.py tests/test_notificaciones.py tests/test_mantenimiento.py tests/test_alcance_mvp_api.py` | 26 passed |
| `pruebas/ejecutar_servicio.sh ms-prediccion -q tests/integracion/test_sembrador_cli.py tests/unidad/test_evaluar_lote.py tests/integracion/test_cliente_diagnosticos.py` | 12 passed |

El recorrido cubre: login → paro → alerta → borrador → decisión R-01 → bitácora → informe, más notificaciones y mantenimiento.

## Seguridad

| Script | Resultado |
|---|---|
| `modo_de_produccion.sh` | OK |
| `montajes_de_claves.sh` | OK |
| `claves_de_servicio.sh` | OK |
| `roles_y_migraciones.sh` | OK |
| `sin_pip.sh` | OK |
| `paridad_ci.sh` | OK |
| `auditoria_dart.sh` | OK |
| `auditoria_dependencias.sh` | OK |
| `base_de_imagenes.sh` | OK |
| `acciones_por_sha.sh` | OK |
| `falsificacion_jwt.sh` | FAIL de entorno: Podman no monta `--secret,type=mount`; falta `/run/secrets/jwt_sa01_publica` |
| `cabeceras_del_proxy.sh` | FAIL de entorno: imagen local sin `/run/secrets/tls.crt` |

Controles de código verificados: denegar por defecto, roles R-01/R-04, aislamiento por PYME (404 ajeno), JWT Ed25519 por cuenta, refresh rotatorio, bloqueo, logs JSON sin secretos, sin cleartext, CA fijada en app.

Trust anchors de la APK pública (3 pruebas nuevas en `configuracion_de_red_test.dart`): `ISRG Root X1` y `GTS Root R4`, sin `@raw/fabpilot_ca`, sin `src="system"`, sin `src="user"`, sin IP del hotspot en `cliente_api.dart`. Cadenas observadas: `*.onrender.com` → LE `YR1` → ISRG X1; `onrender.com` → GTS `WE1` → GTS Root R4.

## Modelo de amenazas STRIDE aplicado al cambio del 30-nov

El mapa completo por activo vive en `docs/arquitectura/flujo-de-datos.md §3`; aquí solo se registra lo que este cambio toca:

| Amenaza | Mitigación vigente | Verificación de hoy | Residual |
|---|---|---|---|
| Suplantación del Técnico en `/cerrar/` | JWT de usuario, rol por petición, PYME del token | 403 para R-04 en `/borradores/` y `/bitacora/`; `PATCH /paros/3/cerrar/` responde 400 (ruta viva) y no 404 | — |
| Manipulación del cierre de Paro | Serializador `fin > inicio`, 409 en cierre duplicado, bitácora de solo inserción | 486 pruebas del núcleo, entre ellas cierre y corrección | — |
| Repudio de la decisión | `referencia=paro:{id}` en bitácora y `traza_id` en diagnóstico | E2E de entrega y bitácora visible en la app | Formato de logs distinto entre núcleo y servicios (DT-82) |
| Divulgación del nombre de máquinas ajenas | `PymeManager` y serializador solo con campos explícitos; `maquina_nombre` derivado de la FK | Prueba nueva: Alerta ajena da 404; contrato sin PYME | Clave NIM expuesta en el chat (DT-83, rotación diferida) |
| Denegación por cajón/barra | Mismo número de peticiones, sin endpoint nuevo | Barra 5/3 con cajón secundario; sin llamadas añadidas | Sin paginación (DT-64) |
| Elevación desde la app | La app solo muestra; Django decide; agente sin herramienta que apruebe/envíe | Guardas de ruta R-04 y T-05 solo crea borradores | Salida del modelo sin sanear (DT-61, `LLM05`) |

Los widgets nuevos reutilizan los átomos, moléculas y plantillas existentes y los tokens de `DESIGN.md`; no se añadió un widget ad-hoc ni una segunda paleta (atomic design, ADR-0041).

## Usabilidad básica

11/11 en `usabilidad_componentes_test.dart`: roles, écran pequeño con texto al 200 %, objetivo táctil visible, historial por máquina e informe legible.

## Verificación desde el teléfono y cierre de UX (29–30-nov)

- `pruebas/render/ui_telefono.sh` contra `https://fabpilot-demo.onrender.com` con las cuentas de demo por variable de entorno: acceso R-04/R-01, Paro creado desde la app y verificado por API (2 → 3), bitácora, borradores, notificaciones y 403 por rol. Capturas en `docs/evidencia/ui-render-2026-11-29/`.
- Hallazgos cerrados: UX-01 (barra 7/5 → **5/3**, secundarios en el cajón), UX-02 (la Alerta muestra el nombre de la Máquina; campo `maquina_nombre` en el contrato con fallback en la app), UX-03 (se retiró «Pendientes de enviar» porque RF-13 está fuera del MVP), FUN-01 (cierre de Paro implementado en la rama y publicado en `main`).
- Honestidad del riesgo: `nivel_de_riesgo = sin_dato` cuando no hay Alerta; antes se mostraba `bajo`. Contrato regenerado y `CONGELADOS.md` actualizado en el mismo cambio.
- Deuda abierta con dueño: **rotar la clave NIM después de la entrega** (apareció en el chat; no se imprime ni se versiona). El diagnóstico presentado en la demo se lee de la Alerta persistida, no de una llamada viva al modelo.

## Límites honestos

- No hay push del sistema; RF-12 se entrega como notificación in-app (ADR 0036).
- No hay offline real; RF-13 sigue 501. RF-05 sí quedó cerrado el 28-nov: `PATCH /paros/{id}/cerrar/` y `/corregir/`, con bitácora; RF-09 pasa por confirmación en la app.
- No hay `pg-riesgo`; C-05 conserva el puntaje en memoria (ADR 0014).
- No hay tablero O-01…O-04 ni scraping.
- Render Free: 0.1 CPU / 512 MB, DB expira en 30 días, cold start tras 15 min inactivo.
- Sin Render CLI/credenciales: `infra/render/` queda listo, pero el despliegue requiere cuenta y secretos.
- `nim_api_key` ya apareció en canal de chat: rotar antes de exponer.
