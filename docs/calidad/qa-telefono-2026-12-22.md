# QA, usabilidad básica y UX en teléfono (2026-12-22)

**Equipo:** moto g52, Android 13, 1080×2400 (387 dp de ancho). **App:** compilación de depuración contra un núcleo desechable con datos sintéticos (`sembrar_demo`), sin los demás servicios. **Quién la recorrió:** un guion por ADB, no personas; no sustituye la prueba con 3 Técnicos (CQ-04).

## Resultado

| Prueba | Resultado |
|---|---|
| `integration_test/app_auditoria_test.dart` en el teléfono | 9/9 (antes de los arreglos; AUD-03 se reescribió por el ADR 0065) |
| Acceso vacío, clave errónea y correcta | Mensajes claros y junto al campo |
| Registrar y cerrar un paro | Fallaban (DT-131, DT-132); corregidos y comprobados |
| Recorrido de Hoy, Máquinas, Paros, Borradores y Bitácora | Sin desbordamientos |
| Letra al 200 % y tema claro | «Rechazar» se partía (corregido, probado con widget; sin repetir en el teléfono). Quedan barra inferior y Bitácora (DT-134) |
| Registros de la app (`logcat_limpio.sh`) | Sin excepciones ni secretos |

## Decisiones de diseño pendientes (DT-134)

- **Barra inferior.** Recomendado: limitar solo la escala de sus etiquetas (la pulsación larga muestra el nombre completo). Alternativas: nombres más cortos o pasar un destino al cajón.
- **Bitácora.** Recomendado: a letra grande, sustituir el formulario fijo por un botón «Escribir en bitácora» que lo abra. Alternativa: que el formulario se desplace con la lista.

## Sin probar

TalkBack, el orden del foco, los anchos de tableta, el trabajo sin conexión y las pantallas que dependen de los microservicios (chat, Manuales, ingesta, diagnóstico).
