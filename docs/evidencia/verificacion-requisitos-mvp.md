# Verificación orquestada de funcionalidad y requisitos del MVP

**Fecha:** 29-nov-2026. **Objetivo:** consultar, sin inventar datos, qué requisitos del MVP están realmente verificados en código, en API y desde el teléfono contra Render.

## Método (`skills-main/`)

| Skill | Uso |
|---|---|
| `zoom-out` | Mapa RF → pantalla P-01…P-27 → componente → prueba (Matriz §6.1/§9.5, `DESIGN.md §8.1`). |
| `diagnose` | Bucle reproducible: suite automatizada → API de Render → captura del teléfono. Ante un fallo, reproducir y aislar antes de hipotetizar. |
| `tdd` | Las pruebas existentes se tratan como especificación; no se escribió código de producto nuevo. |
| `triage` | Cada hallazgo lleva categoría y estado (`docs/agents/triage-labels.md`). |
| `grill-with-docs` | Vocabulario de `CONTEXT.md` y jerarquía ADR-0041 para no renombrar conceptos. |

## Suites ejecutadas

| Comando | Resultado |
|---|---|
| `flutter analyze` | limpio |
| `flutter test` | **198 passed** |
| `pruebas/ejecutar_nucleo.sh -q` | **486 passed** |
| `pruebas/ejecutar_servicio.sh ms-prediccion` | 103 passed |
| `pruebas/ejecutar_servicio.sh ms-agentes` | 161 passed |
| `pruebas/ejecutar_servicio.sh ms-telemetria` | 102 passed |
| `pruebas/ejecutar_arquitectura.sh` | 4 contratos kept, 0 broken |
| `pruebas/contratos_congelados.sh` | 4 contratos sin deriva |
| `pruebas/permisos/generar_matriz_de_acceso.py --comprobar` | 20 acciones, coincide con Matriz §6.1 |
| `infra/render/verificar.sh` | TLS válido; `/salud` 200 tras arranque frío |
| `pruebas/render/ui_telefono.sh` (R-04, sin `--registrar`) | acceso OK, 3 destinos, 403 en `/borradores/` y `/bitacora/` |
| `pruebas/seguridad/*.sh` (6 scripts) | 5 OK; `auditoria_dart.sh` **falla por entorno** (Trivy no alcanza `mirror.gcr.io`) |

Durante la orquestación se corrigió el propio guion de prueba (`ce99dbb`): esperar 180 s al cold start y ocultar el teclado antes de tocar la contraseña. Sin ese arreglo la primera corrida escribió la contraseña en el campo de correo; **no era un fallo de la app**.

## Cobertura de requisitos (nomenclatura de Matriz §6.1 y §9.5)

| RF | Capacidad | Estado | Evidencia |
|---|---|---|---|
| RF-01 | Autenticación con token de corta vida | **OK** | Login R-04/R-01 desde el teléfono; bloqueo y refresh rotatorio en 493 pruebas del núcleo |
| RF-02 | Aislamiento por PYME | **OK** | 404 a recurso ajeno en núcleo; 403 a R-04 en Borradores/Bitácora en Render |
| RF-03 | Alta de máquinas y umbral | **Parcial** | `POST /maquinas/` solo R-01 + formulario; 2 máquinas en Render. Edición de máquina y de componentes en la app sigue en deuda |
| RF-04 | Ingesta de lecturas | **Excepción** | Actor externo (simulador/CSV); sin pantalla propia, con dueño declarado en Matriz §9.6 |
| RF-05 | Registrar y cerrar Paro | **OK** | Paro creado y cerrado desde el teléfono, con confirmación P-22 y entrada `Cerró el paro 4 de Torno CNC 03` en bitácora |
| RF-06 | Puntaje y Alerta por umbral | **Parcial** | Modelo con hash verificado y lote idempotente; en Render corre **un lote en el arranque**, sin temporizador de 15 min (ADR-0014) |
| RF-07 | Diagnóstico por agentes con evidencia | **OK en el dataset curado** | Tras el restablecimiento, la única Alerta de Render tiene Diagnóstico `completo` y cita `L-20481`/`P-1`. La causa de los Diagnósticos ausentes del sembrador sigue sin diagnosticarse (deuda) |
| RF-08 | Repuesto propuesto y Borrador con límite | **Parcial** | T-05 y límite de monto probados; 1 Borrador en Render; no se ejercitó la creación desde la app |
| RF-09 | Decisión humana del Borrador | **Preparado para verificar** | El dataset curado deja 1 Borrador `pendiente` ($1850.00) visible en la app; no se aprobó durante la verificación para conservarlo para la demo |
| RF-10 | Tablero O-01…O-04 | **Fuera** | Fusionado en RF-25 y recortado; responsable de producto |
| RF-11 | Bitácora de personas y agentes | **OK** | Entrada verificada en Render tras el cierre; `traza_id` en diagnóstico; formato de logs desigual (DT-82) |
| RF-12 | Notificaciones in-app | **OK** | Campana con 12 en Render; sin push FCM (ADR-0036) |
| RF-13 | Paros sin conexión | **Fuera** | Servidor 501; entrada retirada del cajón; frontend y backend con dueño |
| RF-18 | Importación CSV | **Parcial** | Backend sin interfaz; excepción con dueño en Matriz §9.6 |
| RF-19 | Mantenimiento sugerido por riesgo y fecha | **OK en la demo** | El dataset curado sembró 1 Notificación `mantenimiento` no leída, visible en la campana; el comando automático sigue sin producir avisos propios observables |
| RF-20 | Bitácora técnica del Técnico | **OK** | Formulario visible en P-19 desde el móvil; `POST /bitacora/` probado. (Ver nota de numeración) |
| RF-21 | Historial por máquina | **OK** | Pestaña en la app y consulta paginada por máquina |
| RF-22 | Informe técnico con nota técnica | **OK** | `GET /informes/tecnico/?maquina_id=7` → 200, Markdown con nota técnica |
| RF-23 | Componentes y repuestos | **Parcial** | Catálogo visible y `POST` en app; falta editar componentes en la app (deuda declarada) |
| RF-25 | Tablero de indicadores | **Fuera** | Sustituido por panel de componentes; decisión cerrada |

## Hallazgos con `triage`

| Id | Categoría / estado | Hallazgo | Siguiente paso |
|---|---|---|---|
| F-01 | `bug` · `needs-info` | Síntoma resuelto en Render: el dataset curado tiene 1 Alerta con Diagnóstico. La causa original (11 de 12 Alertas huérfanas) sigue sin diagnosticarse; el sembrador ya no corre | Solo si se reactiva el sembrador (opción B): instrumentar C-04/NIM y obtener logs |
| F-02 | `bug` · `needs-info` | Síntoma resuelto en la demo: hay 1 Notificación `mantenimiento` sembrada. El comando automático sigue sin generar avisos propios observables | Revisar `fecha_compra`/intervalo si se quiere RF-19 automático fuera de la demo |
| F-03 | `bug` · `needs-triage` | Conflicto de numeración RF: §3.1 define RF-19/20 como mantenimiento/costo de paro, mientras §6.1/§9.5 los usan para bitácora/mantenimiento | Fijar una sola numeración; ADR-0041 da prioridad a §9.5 + evidencia. Dueño: documentación |
| F-04 | `bug` · `ready-for-agent` | FUN-02: el dataset curado ya deja 1 Borrador pendiente, así que P-E02 es ejercitable; no se aprobó durante la verificación para conservarlo | Ejercitar la decisión en la presentación y verificar bitácora; re-sembrar para restaurar el pendiente |
| F-05 | `enhancement` · `ready-for-human` | RF-06: inferencia continua ausente en Render | Endpoint de lote autenticado + cron externo (ADR-0014); medir CQ-03 |
| F-06 | `bug` · `needs-info` | `auditoria_dart.sh` falla por red (Trivy no descarga la DB), no por vulnerabilidad | Repetir con DB en caché o con red; no marcar en verde ni en rojo sin poder ejecutarlo |
| F-07 | `enhancement` · `ready-for-agent` | RF-03/RF-23: editar máquina/componente en la app sigue en deuda | Already declarada en Matriz §9.6; no es nueva |

## Límites de esta verificación

- No se crearon usuarios ni filas arbitrarias. El único dato nuevo fue un Paro creado desde la propia app en la corrida anterior.
- No se probó la versión web `wide` más allá del cajón permanente (sin tabla con filtros).
- No se ejecutaron pruebas con tres técnicos (CQ-04), daltonismo ni TalkBack en dispositivo: siguen sin medir (DT-35).
- La clave NIM sigue sin rotar por decisión del responsable (DT-83).
