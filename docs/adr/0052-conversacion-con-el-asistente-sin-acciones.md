# La Conversación con el Asistente es de solo lectura y está anclada a un contexto

Estado: aceptada (2026-12-04).

**Contexto.** La UX pidió chat desde cada notificación y un botón dentro de la ventana emergente. Un chat con herramientas de escritura repetiría el riesgo que ya evitamos en el grafo: el Asistente propone, la persona decide.

**Decisión.**
1. El término del dominio es **Conversación**; en pantalla se dice “Preguntar al Asistente”. Se abre como hoja modal desde P-10 y desde notificaciones con contexto `alerta` o `mantenimiento`. No se añade un destino a la barra inferior.
2. C-03 persiste `Conversacion` y `MensajeDeConversacion`, responde 202 y el cliente consulta el estado; se reutiliza el patrón asíncrono del ADR 0048.
3. C-04 usa solo herramientas de lectura T-01, T-02, T-03, T-06 y T-07. Nunca T-04 ni T-05. La salida es JSON validado; toda cita debe pertenecer al conjunto recuperado.
4. Si no hay evidencia, la respuesta es **Sin evidencia suficiente** con 200, no un error. Si el usuario pide aprobar, crear Borrador o pagar, el Asistente se niega y remite a la pantalla correspondiente.
5. El contenido aún no aprobado se puede consultar durante la revisión, pero sus citas son `I-<ingesta>#sN`, marcadas “no aprobado”. Nunca se guardan como Evidencia de un Diagnóstico. Las citas `M-<documento>#pN` siguen siendo las únicas válidas para knowledge aprobado.
6. Límites: 500 caracteres por pregunta, 6 mensajes de historial, 10 turnos por conversación, 20 mensajes por hora y usuario/PYME, timeout de 20 s. Una conversación abierta por contexto y usuario.
7. Retención por defecto: 90 días para conversaciones y 1 año para auditoría; configurable. Nombres, correos, series y tokens se enmascaran antes del modelo y de las trazas. Producción usa `TrazadorEnLog`; LangSmith solo en dev/CI (ADR 0047).

**Riesgo aceptado.** Las respuestas pueden ser menos fluidas que un chat con streaming, pero son verificables y no bloquean la pantalla.

**Consecuencias.** Modelos en C-03, endpoint en C-04, puertos de solo lectura, organismos de Atomic Design y pruebas de inyección, citas, IDOR y límite de tasa.

**Alternativas descartadas.** Reutilizar el grafo de diagnóstico; streaming de tokens; chat con permisos para aprobar o pagar; nueva pantalla de navegación.
