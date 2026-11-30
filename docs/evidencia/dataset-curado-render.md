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

(se completa después del siguiente deploy)
