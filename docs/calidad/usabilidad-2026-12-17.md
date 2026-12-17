# Sesión de usabilidad en teléfono · 2026-12-17

Protocolo de la prueba de usabilidad de FabPilot en un dispositivo Android real. Estado: **preparado, sin ejecutar** (necesita una persona manejando la app).

## 1. Objetivo y pregunta

¿Puede una persona de una PYME completar las tareas de su rol (R-01 administrador, R-04 técnico) sin ayuda, en un tiempo razonable, y qué fricción encuentra?

No es una prueba de rendimiento ni de seguridad: eso se audita con los logs (`pruebas/usabilidad/`).

## 2. Preparación (HITL)

- Teléfono con la app de depuración instalada y `adb reverse tcp:8443 tcp:8443`.
- Pila local con datos sintéticos: PYME demo, 2 máquinas, 2 alertas con diagnóstico, 1 manual aprobado, 1 borrador.
- Usuarios de la sesión: un R-01 y un R-04 de la PYME demo. Nunca credenciales del despliegue real.
- Captura de logs durante toda la sesión:
  `pruebas/usabilidad/capturar_logs.sh /tmp/opencode/sesion-usabilidad 3600`
- Consentimiento (ver §6) y hoja de observación impresa o en un editor.

## 3. Tareas

Se dan por escrito, con el objetivo del negocio, no los pasos. La persona intenta; no se ayuda salvo que se bloquee 3 minutos.

### R-01 (administrador)

| # | Objetivo | Resultado esperado |
|---|---|---|
| A1 | Entra a la app por primera vez | Inicio de sesión y llegada al panel sin instrucciones |
| A2 | Mira el estado de su planta y encuentra la máquina con mayor riesgo | Panel con datos y máquina identificada |
| A3 | Abre la alerta y entiende por qué se generó y qué se recomienda | Alerta con causa, evidencia y siguiente paso claros |
| A4 | Pregunta al Asistente algo sobre esa alerta | Respuesta con cita visible y sin acciones de riesgo |
| A5 | Revisa las tareas de un manual pendiente y lo aprueba o rechaza | Decisión tomada con lo que ve en pantalla |
| A6 | Revisa un borrador de orden y lo aprueba o rechaza | Decisión tomada y confirmación visible |
| A7 | Prepara un pago de prueba | URL de checkout abierta fuera de la app; sin pedir tarjeta dentro |
| A8 | Registra un paro sin red y lo sincroniza al volver | Nada perdido, nada duplicado, aviso claro del estado |
| A9 | Consulta el plan de mantenimiento de una máquina | Fuente visible y sin acciones de pago |

### R-04 (técnico)

| # | Objetivo | Resultado esperado |
|---|---|---|
| T1 | Entra y ve solo lo que su rol permite | Sin pantallas administrativas |
| T2 | Consulta una alerta y su evidencia | Lectura sin acciones de decisión |
| T3 | Registra un paro y lo cierra con la causa corregida | Guardado y estado coherente |
| T4 | La sesión vence a mitad: reautentica | Vuelve a donde estaba sin perder lo escrito |
| T5 | Intenta algo que no puede hacer | Se le explica, no se le muestra un error crudo |

## 4. Métricas por tarea

- **Éxito**: sí / sí con ayuda / no.
- **Tiempo**: con cronómetro, de la instrucción a la confirmación.
- **Errores**: toques equivocados, reintentos, mensajes de error vistos.
- **SEQ** (Single Ease Question, 1–7): «¿Qué tan fácil o difícil fue esta tarea?».
- **Comentario en voz alta** mientras lo hace (sin interrumpir).

Al final:

- **SUS** (10 afirmaciones, escala 1–5 de «nada de acuerdo» a «muy de acuerdo»): puntuación 0–100; referencia ≥ 68 como media.
- **Opinión abierta**: qué se llevaría, qué le sobra, qué le dio miedo de romper.

## 5. SUS (traducido, se alterna positivo/negativo)

1. Creo que me gustaría usar esta app a menudo.
2. Encontré la app innecesariamente complicada.
3. Pensé que la app era fácil de usar.
4. Creo que necesitaría apoyo técnico para poder usarla.
5. Las funciones de la app están bien integradas.
6. Vi demasiada inconsistencia en la app.
7. Imagino que la mayoría la aprendería rápido.
8. La encontré muy engorrosa de usar.
9. Me sentí muy seguro usando la app.
10. Necesité aprender muchas cosas antes de poder usarla.

Puntuación: ítems impares = respuesta − 1; pares = 5 − respuesta; suma × 2,5.

## 6. Consentimiento y datos

- Se explica: a qué se dedica el proyecto, qué se graba (pantalla y voz solo si acepta), cuánto tiempo (45–60 min), y que puede parar en cualquier momento.
- Datos sintéticos: nunca se pide ni se muestra información real de una PYME o de una persona.
- Las grabaciones y notas se guardan sin nombres; al terminar la sesión se borra lo que no se haya consentido.
- No se recoge ningún dato personal en los logs: la captura se revisa con `correlacionar.py` antes de conservarla.

## 7. Al terminar

1. Parar la captura y correlacionar: `python3 pruebas/usabilidad/correlacionar.py /tmp/opencode/sesion-usabilidad --pyme <id>`.
2. Volcar resultados en este documento (§8): tabla por tarea, SUS, SEQ medio, comentarios.
3. Cada fricción seria → fila DT en `deuda-tecnica.md` con severidad y criterio de aceptación.
4. Solo entonces se actualizan DT-34, DT-35 y CQ-04 en `calidad/iso25012-25040.md` §3.

## 8. Resultados

Pendiente: la sesión no se ha ejecutado.
