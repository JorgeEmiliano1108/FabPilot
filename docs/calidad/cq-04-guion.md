# CQ-04: guion de validación con técnicos

Estado: **material preparado (2026-12-11), sesión pendiente**. CQ-04 mide «usuarios de validación que registran un paro sin ayuda» con umbral 1.00 `[meta propuesta]` (`docs/calidad/iso25010.md` §2). La prueba asociada es P-E01: «un técnico registra y cierra un paro desde la app».

Este documento es el material de la sesión: lo usa una persona moderadora con 3 técnicos de planta, uno por vez, 45–60 minutos por sesión. No sustituye a la prueba automatizada `integration_test/`; mide personas usando la app real.

## 1. Objetivo y decisiones

- **Pregunta:** ¿un técnico nuevo completa el recorrido de capturar, guardar sin red, enviar y cerrar un paro sin ayuda?
- **Éxito:** 3 de 3 completan las tareas T2, T3 y T4 sin ayuda (CQ-04 = 1.00).
- **Además se registra:** tiempo por tarea, errores, ayudas pedidas, satisfacción (SEQ 1–7) y citas. Un tiempo alto no es un fallo de CQ-04, pero es un hallazgo.
- **No es una prueba de velocidad ni de la pila completa:** el teléfono habla con la pila de pruebas o con el repositorio falso de la app, según lo prepare quien modere. Se anota cuál se usó.

## 2. Participantes y logística

- **3 técnicos** con el rol R-04 (Técnico) en la app y en la base de pruebas. Si una persona abandona antes de T4, se sustituye: CQ-04 exige 3 recorridos completos.
- **Moderador** (guía la sesión) y **observador** (anota tiempos, errores y citas; no interviene).
- **Duración:** 45–60 min. Reparto: 5 de bienvenida, 40 de tareas, 5–10 de cierre.
- **Privacidad:** los participantes se identifican como **P1, P2 y P3**. No se guardan nombres, correos ni grabaciones de pantalla con tokens. Las notas van en `docs/evidencia/cq-04-<fecha>/` con la hoja de registro escaneada o transcrita.
- **Consentimiento verbal:** se explica que se prueba la app, no a la persona, y que puede parar en cualquier momento.
- **Cuenta:** correo y contraseña de una cuenta R-04 de la pila de pruebas en la ficha que se entrega. No usar la cuenta personal de nadie.

## 3. Material

- Teléfono Android con la **APK release firmada** instalada (el mismo que se entrega). Si hay un moto g52 disponible, es el dispositivo de referencia.
- Datos limpios: antes de cada sesión, borrar datos de la app (`adb shell pm clear <paquete>`) y dejarla en la pantalla de inicio.
- Escala de texto del sistema al 100 % (y una tarea opcional al 200 % si el participante lo pide).
- Máquina del catálogo de pruebas: **Torno CNC 03** (id 7). Una segunda máquina para el paro sin red si existe (p. ej. Fresadora CNC 02).
- Modo avión o desconexión de red para T3.
- Cronómetro, hoja de registro impresa (§7), lápiz.
- Cuestionario SEQ impreso o dictado: «¿Qué tan fácil o difícil fue la tarea? 1 = muy difícil, 7 = muy fácil».

## 4. Reglas de la moderación

**Se puede:**
- Repetir el enunciado de la tarea tal como está escrito.
- Preguntar «¿qué esperas que pase si tocas ahí?» o «¿qué harías ahora?».
- Recordar que se puede tocar atrás o cancelar.

**No se puede:**
- Señalar botones, campos o destinos, ni dictar pasos («toca Registrar paro»).
- Decir dónde está un error o cómo corregirlo.
- Responder preguntas de la app con la solución; se devuelve la pregunta («¿tú qué crees que hace?»).
- Interrumpir mientras la persona prueba. El observador anota y espera.

Si una persona pide ayuda explícita, se anota **una ayuda** y se da la mínima neutra posible. Si sin ella no puede avanzar, la tarea cuenta como **no completada**.

## 5. Tareas

Cada tarea tiene un criterio observable. El observador anota inicio/fin, resultado (completa / completa con ayuda / abandona), errores y citas.

| # | Min | Tarea (se lee tal cual) | Criterio de éxito |
|---|---|---|---|
| T0 | 5 | «Vamos a probar una app nueva de la planta. No te estoy evaluando a ti. Puedes parar cuando quieras. ¿Aceptas que tome notas y tiempos sin tu nombre?» | Consentimiento verbal |
| T1 | 10 | «Entra a la app con el correo y la contraseña de esta ficha.» | Llega a la pantalla principal sintiéndose dentro |
| T2 | 10 | «Registra un paro no planificado en el Torno CNC 03 porque hubo un atasco de viruta.» | El paro aparece registrado (o en pendientes) con la causa escrita |
| T3 | 10 | «Ponte el modo avión con [ayuda del sistema si hace falta] y registra otro paro en [Fresadora CNC 02] por ruido en el husillo.» | Aparece en «Pendientes de envío» y la app avisa que se guardó en el teléfono |
| T4 | 10 | «Vuelve a quitar el modo avión y envía lo que quedó pendiente.» | La cola queda vacía (o el paro pasa a enviado) y no se duplica |
| T5 | 5 | «Cierra el paro que quedó abierto del Torno CNC 03.» | El paro abierto desaparece de la lista tras confirmar |
| T6 | 5 | «Cierra sesión y vuelve a entrar con la misma cuenta.» | Vuelve a entrar; sus paros siguen ahí, sin pedir ayuda |
| T7 | 5 | SEQ y preguntas abiertas (§6) | Respuestas anotadas |

Si el participante ya trae un paro abierto en la máquina de T2, usar otra máquina o cerrar el anterior antes de empezar; se anota en la hoja.

## 6. Cierre: SEQ y preguntas abiertas

1. SEQ de cada tarea (1–7).
2. «¿Qué fue lo más confuso?» / «¿Qué esperabas que pasara y no pasó?»
3. «Si mañana tuvieras que capturar un paro real, ¿te sentirías capaz? ¿Qué te faltaría?»
4. «¿Usarías esto con guantes / a plena luz del sol / sin señal?» (observaciones del técnico, no prueba).

## 7. Hoja de registro

Una hoja por participante.

```
Participante: P__    Fecha: ____    Dispositivo: ____    Build/APK: ____
Pila: [ ] servidor de pruebas  [ ] repositorio falso    Escala de texto: ___ %
```

| Tarea | Inicio | Fin | Tiempo | Resultado | Errores (n) | Ayudas (n) | Notas / cita |
|---|---|---|---|---|---|---|---|
| T1 Entrar | | | | ☐ completa ☐ con ayuda ☐ abandona | | | |
| T2 Registrar paro | | | | ☐ completa ☐ con ayuda ☐ abandona | | | |
| T3 Sin red | | | | ☐ completa ☐ con ayuda ☐ abandona | | | |
| T4 Enviar cola | | | | ☐ completa ☐ con ayuda ☐ abandona | | | |
| T5 Cerrar paro | | | | ☐ completa ☐ con ayuda ☐ abandona | | | |
| T6 Reentrar | | | | ☐ completa ☐ con ayuda ☐ abandona | | | |

```
SEQ: T1 __ T2 __ T3 __ T4 __ T5 __ T6 __
Observaciones:
```

## 8. Clasificación de hallazgos

Al terminar las tres sesiones, cada hallazgo se clasifica y se registra:

- **Bloqueante:** no puede completar T2, T3 o T4, o pierde un paro. Rompe CQ-04 (0 de 3 o 1 de 3) y detiene el pulido visual.
- **Mayor:** completa con ayuda en una tarea del recorrido, o un error que repite y no entiende.
- **Menor:** duda cosmética o de redacción.

Los bloqueantes y mayores se documentan como DT o se arreglan en el corte 3; los menores se acumulan al pulido visual (corte 5). Después de la sesión:

1. Actualizar `docs/calidad/iso25010.md` §2 (CQ-04: fecha, valor, instrumento).
2. Guardar la evidencia en `docs/evidencia/cq-04-<fecha>/` (hojas, capturas sin datos sensibles, resumen).
3. Si un hallazgo contradice una fila de `docs/deuda-tecnica.md`, corregir la fila (el guardarraíl `pruebas/estado_del_backlog.sh` comprueba la verdad de lo afirmado).
