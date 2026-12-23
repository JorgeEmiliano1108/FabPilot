# QA, usabilidad básica y UX en teléfono (2026-12-22)

**Equipo:** moto g52, Android 13, 1080×2400 (387 dp de ancho). **App:** compilación de depuración contra un núcleo desechable con datos sintéticos (`sembrar_demo`), sin los demás servicios. **Quién la recorrió:** un guion por ADB, no personas; no sustituye la prueba con 3 Técnicos (CQ-04).

## Resultado

| Prueba | Resultado |
|---|---|
| `integration_test/app_auditoria_test.dart` en el teléfono | 9/9 (antes de los arreglos; AUD-03 se reescribió por el ADR 0065) |
| Acceso vacío, clave errónea y correcta | Mensajes claros y junto al campo |
| Registrar y cerrar un paro | Fallaban (DT-131, DT-132); corregidos y comprobados |
| Recorrido de Hoy, Máquinas, Paros, Borradores y Bitácora | Sin desbordamientos |
| Letra al 200 % y tema claro | «Rechazar» se partía (corregido, probado con widget; sin repetir en el teléfono). La barra inferior y la Bitácora se corrigieron el 2026-12-23 (DT-134) |
| Registros de la app (`logcat_limpio.sh`) | Sin excepciones ni secretos |

## Decisiones de diseño (DT-134, resueltas el 2026-12-23)

- **Barra inferior:** sus etiquetas crecen solo mientras quepan en una línea (en este teléfono, casi nada).
- **Bitácora:** con letra grande, el formulario se abre desde el botón «Escribir en bitácora».

Ambas quedan descritas en `DESIGN.md` §10 y probadas en `app/test/funciones/letra_grande_test.dart`.

## Sin probar

TalkBack, el orden del foco, los anchos de tableta, el trabajo sin conexión y las pantallas que dependen de los microservicios (chat, Manuales, ingesta, diagnóstico).
