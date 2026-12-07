# PRD · Ola 4: verdad operativa

Estado: `needs-triage` (2026-12-05). Fuente: conversación de planificación y auditoría de código sobre `area/app` @ `154cf8a`.

## Problem Statement

La demo funciona y la app está auditada, pero la producción no cumple lo que la documentación declara. El puntaje de riesgo se guarda en memoria y se pierde en cada reinicio; nadie dispara la evaluación cada 15 minutos; la sincronización de paros responde `501`; el proxy no propaga la identidad de correlación; la clave de NIM se materializa en un archivo temporal; y no existe un interruptor para detener al Asistente. El backlog y el registro de deuda marcan como cerradas varias de esas brechas, así que el equipo no puede saber qué está hecho sin leer el código.

## Solution

Una ola corta que alinea código, operación y evidencia antes de añadir funciones. Primero se integran las ramas y se reconcilia la verdad documental; después se cierran ocho rebanadas verticales P0 (persistencia del riesgo, disparo del lote, correlación en el borde, interruptor del Asistente, rotación de la clave NIM y sincronización de paros); por último se endurecen permisos, secretos, telemetría, red y tablero. Cada rebanada se entrega con un test que falló primero, criterios de aceptación y un rollback documentado.

## User Stories

1. Como Administrador, quiero que el puntaje de riesgo sobreviva a un reinicio del servicio, para que el historial no se pierda.
2. Como Administrador, quiero que cada máquina se evalúe cada 15 minutos, para cumplir la frecuencia acordada.
3. Como Técnico, quiero que una alerta aparezca como máximo 60 segundos después del cálculo, para reaccionar a tiempo.
4. Como Auditor, quiero un registro por predicción con ventana, puntaje y umbral, para reconstruir qué se decidió.
5. Como Técnico, quiero sincronizar un lote de paros offline sin duplicados, para trabajar sin cobertura.
6. Como Técnico, quiero que un reenvío del mismo paro no cree otro registro, para confiar en el historial.
7. Como Operador, quiero que cada petición lleve un `X-Request-ID` desde el proxy hasta los servicios, para seguir una incidencia de extremo a extremo.
8. Como Operador, quiero apagar el grafo del Asistente con un cambio de configuración y sin redesplegar, para contener una inyección de instrucciones.
9. Como Operador, quiero rotar la clave de NIM sin que quede en un archivo temporal, para reducir la superficie de fuga.
10. como Seguridad, quiero que los secretos sensibles se monten con permisos restrictivos, para que un proceso no pueda leer los de otro.
11. Como Seguridad, quiero una matriz de denegación que cubra todos los endpoints, para demostrar que la PYME y el rol se respetan.
12. Como Administrador, quiero ver un tablero con el estado real de mis máquinas, para priorizar el mantenimiento.
13. Como Técnico, quiero que los rechazos de lecturas no llenen una tabla, para que un anónimo no agote el almacenamiento.
14. Como Operador, quiero que el simulador no arranque con una bandera de desarrollo en producción, para no depender de certificados inseguros.
15. Como Responsable, quiero que un issue solo se cierre cuando haya evidencia ejecutable, para no volver a declarar hecha una brecha abierta.
16. Como Responsable, quiero que las decisiones de persistencia y disparo queden registradas en un ADR, para no reabrirlas en cada iteración.
17. Como Auditor, quiero que la app auditada sea la que está en `main`, para que la evidencia corresponda al release.
18. Como Administrador, quiero que la paginación y una clave de firma separada protejan la API, para limitar el impacto de una filtración.
19. Como Técnico, quiero que el diagnóstico asíncrono no pierda trabajo al reiniciar, para no ver estados «En proceso» eternos.
20. Como Responsable, quiero que el contrato de sincronización de paros tenga una sola definición, para que la app y el núcleo no divergan.
21. Como Operador, quiero ejecutar la corrida de CI y verla verde, para saber que la integración es real.
22. Como Seguridad, quiero una guía de respuesta a incidentes y su simulacro, para actuar sin improvisar.
23. Como Responsable, quiero fijar RPO y RTO con un simulacro, para saber qué dato se puede perder.
24. Como Técnico, quiero que el enmascarado de nombres se pruebe en la ruta real, para no enviar datos personales al modelo.

## Implementation Decisions

- El riesgo se persiste en un módulo de almacenamiento propio detrás del puerto de salida que ya define C-05, con contenedor y volumen dedicados. No se comparte la base del núcleo ni la de telemetría.
- El disparo del lote sale de C-05 y pasa a un temporizador externo que llama a un endpoint interno idempotente. La evaluación deja un registro auditable por máquina y ventana.
- El proxy es la única fuente del identificador de correlación; los servicios conservan la generación local como respaldo para llamadas directas.
- El interruptor del Asistente es una configuración de arranque, no un despliegue; apagado devuelve un estado explícito y deja constancia en la traza.
- La clave de NIM se entrega como archivo de secreto, sin materialización en directorios temporales y con runbook de rotación.
- La sincronización de paros agrega un lote con identificadores de cliente, marcas de captura y recepción, y reglas de conflicto; el envío por paro queda como respaldo.
- El outbox durable y la enmienda del ADR de diagnóstico asíncrono se entregaron en la Ola 5 (`docs/adr/0061-outbox-durable-de-diagnosticos.md`); la Ola 4 los dejó fuera.
- Cada rebanada se publica como una historia independiente con su propio rollback; ninguna depende de un despliegue simultáneo de todas.

## Testing Decisions

- Un test bueno ejercita el comportamiento observable a través de la interfaz pública: una petición HTTP, un archivo de configuración renderizado o un contrato de persistencia.
- Se prueba persistencia con reinicio del adaptador, disparo con el temporizador, correlación con la plantilla renderizada, interruptor por estado, sincronización con UUID duplicado y denegación por rol y PYME.
- Se reutiliza la prioridad existente: contratos por adaptador, scripts de seguridad del proxy y secretos, y la suite del núcleo. No se mockean colaboradores internos para demostrar comportamiento de usuario.
- Antes del primer test de cada rebanada se ejecuta el script correspondiente y se confirma que falla por el síntoma descrito.

## Out of Scope

Sensores, PLC/SCADA, iOS y escritorio, ERP, pagos reales, aprobación autónoma, notificaciones push, OCR, scraping masivo, GPU y el tablero O-01…O-04. RF-10 se reabrió por decisión del responsable (2026-12-06) como indicadores del tablero (`GET /api/v1/tablero/`), sin recuperar los cuatro tableros originales. Tampoco se incluyen el outbox durable ni la enmienda del ADR 0048, que se revisan en la Ola 5. Stripe sigue en sandbox con el interruptor desactivado y la ingesta, la conversación, el CAG y el pago permanecen deshabilitados por defecto.

## Further Notes

Las decisiones de esta ola están registradas en `docs/adr/0055-pg-riesgo-y-disparo-externo.md`. La reconciliación del backlog está en `docs/evidencia/fase0-backlog.md`, porque `.scratch/` no se versiona. Los P0 se numeran WP-01 a WP-08 y los P1 WP-09 a WP-14 en el plan; los HITL (rotación de NIM, secretos de Stripe, evaluación con NIM real, RPO/RTO y TLS interno) requieren dueño y ventana antes de ejecutarse.
