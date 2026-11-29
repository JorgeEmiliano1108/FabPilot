# Fuente única de verdad documental y nomenclatura de pantallas

Estado: aceptada (2026-11-28).

## Contexto

Cuatro artefactos describen el mismo MVP con números, paletas y nombres distintos:

- `El diseño de Fab.docx` (fuera del repo): pantallas P-01 a P-22, paleta de Google Stitch (`#F8F9FF`, `#0F172A`, `#D32F2F`), Inter y objetivos de 56–64 dp.
- `Plan_Desarrollo_FabPilot_v4.docx`: portada v5.0 y tabla de control v4, 396/153/86 pruebas, equipo de dos personas a 6 h/día, cierre 27-nov en varias filas, RF-10 y RF-25 duplicados.
- `DESIGN.md` v0.2: pantallas P1 a P7, 188 pruebas, paleta `#1F5FA8`, Roboto y objetivos de 48/56 dp.
- Código Flutter y Django: rutas `/maquinas`, `/paros`, `/borradores`, `/alerta/:id`, siete destinos para R-01 y cinco para R-04, 191 pruebas de app y 455 del núcleo según la evidencia del 27-nov.

La Matriz §9.5 y `docs/seguridad/evidencia-mvp-entrega.md` ya describen un estado más avanzado que el Plan v4. El riesgo no es estético: un evaluador puede encontrar tres respuestas distintas a «¿cuántas pruebas hay?», «¿cuál es el color primario?» o «¿cómo se llama la pantalla de decisión?».

Esta decisión no reabre los acuerdos cerrados: entrega documental del 30-nov-2026, colchón del 27-nov, Opción B (una persona, 9 h/día, ocho días secuenciales), NIM alojado con fallback, red neuronal real con línea base, AG-05 y T-06 sobre catálogo semilla, sin scraping (ADR 0030) y tablero RF-25 fuera del MVP.

## Decisión

1. **Alcance y estado.** Manda `MATRIZ_TRAZABILIDAD.md §9.5`, con `docs/seguridad/evidencia-mvp-entrega.md` como evidencia de ejecución. El Plan de desarrollo se corrige contra esa fuente; no al revés.
2. **Requisitos.** `Plan_Desarrollo_FabPilot_v4.docx` es el catálogo de RF, RNF y casos de uso, con los estados actualizados. Las Tablas 5, 6, 15 y 16 se reconcilan con la Matriz antes del cierre.
3. **UI y UX normativa.** Manda `DESIGN.md` junto con `app/lib/nucleo/tema/tokens.dart`. `El diseño de Fab.docx` pasa a ser narrativa de producto y anexo aspiracional: deja de ser normativo y se versiona en el repo como `docs/diseno/el-diseno-de-fab-v2.md`.
4. **Nomenclatura oficial.** P-01 a P-27 en documentos. El código conserva sus rutas, clases y nombres de archivo; la correspondencia se publica en `DESIGN.md §8`. No se renombran archivos, clases ni rutas antes del 30-nov.
5. **Paleta oficial.** La de `tokens.dart`. La paleta del `.docx` queda como referencia visual histórica; el rojo único `#D32F2F` no sustituye a los tres niveles de riesgo con forma, color y texto.
6. **Cobertura.** Toda pantalla nueva cita al menos un RF. Todo RF del MVP cita al menos una pantalla o una excepción justificada en la tabla de deuda.
7. **Excepciones.** Toda excepción queda registrada con dueño, motivo y fecha. Ninguna se presenta como si estuviera hecha.
8. **Numeración ADR.** Este documento es ADR-0041. ADR-0036 ya está aceptado para notificaciones en-app (`docs/adr/0036-notificaciones-en-app.md`), por lo que no se reutiliza.

## Consecuencias

- Se elimina la duplicidad RF-10/RF-25: queda una sola definición del tablero, recortada del MVP.
- Se corrigen los recuentos de pruebas: una sola tabla, con fecha y comando reproducible.
- Se documenta la navegación real (siete destinos para R-01, cinco para R-04) como deuda hasta su reducción a 5/3.
- RF-12, RF-19 y RF-03 pasan a «hecho» con sus ADR, y RF-05 queda pendiente de cierre de paro hasta Fase 3.
- Los identificadores RNF-10, RNF-11 y RNF-12, usados en el `.docx` pero nunca definidos, se retiran y se sustituyen por RF-08, INT-01 e INT-03/RF-13 según su significado.
- `El diseño de Fab.docx` puede seguir creciendo como material de presentación sin alterar el alcance de la entrega.

## Alternativas descartadas

- **El `.docx` como fuente normativa:** obligaría a rehacer paleta, tipografía y pantallas en 48 h, y su rojo único incumple la codificación triple de riesgo.
- **El código como fuente normativa:** el código implementa, pero no define alcance; hoy contiene pantallas muertas (P6) y promesas que el servidor no cumple (RF-13).
- **Mantener los cuatro documentos sin jerarquía:** es el estado actual y la causa de las contradicciones verificadas el 28-nov-2026.
- **Reutilizar ADR-0036:** ya describe una decisión distinta y aprobada.
