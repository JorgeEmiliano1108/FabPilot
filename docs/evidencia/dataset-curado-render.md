# Dataset curado en Render — verificación del 29-nov-2026

## Antes

14 Alertas (13 sin Diagnóstico), 16 Notificaciones, 1 Borrador aprobado. Causa: el sembrador de C-05 guardaba su idempotencia en `/tmp` del contenedor y C-05 dedupe en memoria; cada reinicio creaba una Alerta y su Notificación.

## Después del arranque con `limpiar_demo --si-crecio`

| Recurso | Conteo | Comprobación |
|---|---|---|
| Máquinas | 2 | `Torno CNC 03` con riesgo `alto`, `Prensa 200T` con `sin_dato` |
| Alertas | 1 | Con Diagnóstico `completo` y Evidencia citada |
| Borradores | 1 | `pendiente`, `$1850.00 MXN`, dentro del límite de la PYME |
| Notificaciones | 2 | Una `alerta` y una `mantenimiento`, ambas sin leer |
| Paros | 1 | Abierto, listo para ejercitar el cierre |
| Bitácora | 4 | Incluye `Demo restablecida (simulación)` |
| Componentes / Repuestos | 1 / 1 | Catálogo semilla disponible |

## Decisiones aplicadas

- C+A: limpieza de las filas que crecen y arranque sin sembrador en Render.
- La bitácora no se borra (trigger de solo inserción RF-11); se añade una entrada de restablecimiento.
- Usuarios y máquinas se conservan; `sembrar_demo` es idempotente.
- El arranque decide por conteos reales (`--si-crecio`), no por variables del dashboard: Render no sincroniza `render.yaml`.
- Pendiente de decisión: B (dedupe persistente en C-03/C-05) y RF-25 / «Estado de la operación».

## Pruebas

`pruebas/ejecutar_nucleo.sh -q` → **493 passed** (7 de `test_limpiar_demo.py`: guard de PYME, orden de borrado, conservación de bitácora, idempotencia y modo `--si-crecio`).

## Verificación tras un segundo reinicio

Tras un nuevo deploy (commit `f6a501e`) los conteos **no crecieron**: 1 Alerta con Diagnóstico, 2 Notificaciones (`alerta` + `mantenimiento`), 1 Borrador `pendiente`, 1 Paro abierto, 4 entradas de bitácora. El arranque solo volvió a sembrar (`demo_estable`).

## Verificación desde el teléfono

| Comprobación | Captura | Resultado |
|---|---|---|
| R-04: un solo Paro abierto y 3 destinos | `dataset-curado-render/tecnico-paros-unico.png` | OK |
| R-01: 2 máquinas (`alto` y `sin_dato`) y campana con badge 2 | `dataset-curado-render/admin-maquinas-badge-2.png` | OK |
| R-01: Borrador `pendiente` con Aprobar/Rechazar (P-E02 ya es ejercitable) | `dataset-curado-render/admin-borrador-pendiente.png` | OK |
| R-01: Notificaciones de ambos tipos, sin leer | `dataset-curado-render/admin-notificaciones-tipos.png` | OK |

No se aprobó el Borrador: queda pendiente para la presentación al asesor.

## Deuda que queda registrada

- La causa de que C-04 no produjera Diagnóstico para las Alertas del sembrador **no quedó diagnosticada** (sin logs de Render): el síntoma desapareció porque el sembrador ya no corre. Si se reactiva (opción B), hay que instrumentar C-04/NIM antes.
- El comando `generar_notificaciones_mantenimiento` no producía avisos propios observables; la Notificación de mantenimiento de la demo la crea `sembrar_demo`. **Resuelto el 2026-12-11 (ADR 0062):** el comando corre por timer Quadlet diario (`generar-notificaciones.timer`) y crea una Notificación no leída por Máquina y fecha; es el productor real de los avisos de Modo Básico.
