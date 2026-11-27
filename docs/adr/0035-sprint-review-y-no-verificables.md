# Sprint Review, Retrospective y registro de no verificables

Estado: aceptada (2026-11-23).

**Contexto.** La entrega es el lunes 30-nov. La regla del usuario es «cero deuda técnica nueva»: cada requisito del alcance final debe tener prueba o declaración explícita de «no verificable en esta entrega» en la Matriz, con dueño, fecha y justificación.

**Decisión.**
1. El 30-nov se hacen **Sprint Review + Retrospective** con agenda mínima: (a) demo E2E del recorrido completo, (b) evidencia (capturas y APK), (c) lectura de la Matriz con recortes y no verificables, (d) Retrospective con tres columnas (qué funcionó, qué falló, acción con dueño).
2. Todo lo que no entre se registra en `docs/MATRIZ_TRAZABILIDAD.md` §8 como «no verificable en esta entrega», con **dueño post-MVP** y justificación. Nunca se escribe «se hará después» sin esos tres campos.
3. Los artefactos del Review son: APK firmado, `docs/seguridad/evidencia-apk.md`, Matriz actualizada y esta ADR.

**Riesgo aceptado.** Declarar «no verificable» puede percibirse como entrega incompleta. Mitigación: la Matriz distingue explícitamente «fuera de alcance», «recortado por capacidad» y «no verificable por falta de entorno», cada uno con dueño.

**Consecuencias.** Se añade la sección §8 ampliada en la Matriz y el apartado de evidencia del APK.

**Alternativas descartadas.** Diferir el Review a la semana siguiente (pierde la retroalimentación el mismo día); marcar como «cumple» requisitos sin prueba (rompe la trazabilidad).
