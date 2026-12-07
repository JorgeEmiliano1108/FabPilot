# Reapertura del tablero de indicadores (RF-10)

Estado: aceptada (2026-12-06). Reabre parcialmente la decisión de la Matriz §9.2/§9.5, que tenía RF-25 fuera del MVP.

**Contexto.** El tablero O-01…O-04 se retiró del MVP y su código quedó como esqueleto no ruteado. El responsable decidió en la Ola 4 que el Administrador necesita ver el estado real de sus máquinas para priorizar mantenimiento, y pidió WP-13 (tablero y notificaciones). Los cuatro tableros originales siguen siendo un alcance de producto distinto, con necesidades de datos que hoy no están disponibles.

**Decisión.**
1. Se entrega un indicador único del mes por PYME, filtrable por Máquina: horas de paro no planificado, disponibilidad, MTBF, MTTR y precisión de alertas, con `sin_datos` y valores `null` cuando no hay Paros.
2. La función de cálculo es pura y vive en `aplicaciones/activos/tablero.py`; la vista `GET /api/v1/tablero/` solo traduce HTTP y devuelve 404 si el filtro de Máquina pertenece a otra PYME (P-S02).
3. Las métricas se calculan sobre el mes completo y se prueban contra un cálculo manual, no contra la propia función.
4. En la app es un destino secundario de R-01; R-04 no lo ve. La guarda solo oculta: Django vuelve a decidir el permiso en cada petición.
5. RF-25 (O-01…O-04) permanece fuera. Esta decisión no recupera esos cuatro tableros.

**Riesgo aceptado.** Los datos son los que ya existen en C-03 (Paros, Alertas, Diagnósticos y Borradores). Sin lecturas de sensores reales, MTBF y disponibilidad son indicadores del tiempo registrado, no una medida de confiabilidad de planta. El modelo de negocio debe validar las cifras antes de usarlas para decisiones de compra.

**Consecuencias.** Matriz §3.1/§4.1/§6.1/§9.2/§9.5, PRD (Out of Scope) y README actualizados; contrato OpenAPI regenerado; app con pantalla P6 y navegación; `DT-18` y `DT-36` con la nueva ruta en la matriz de denegación.

**Alternativas descartadas.** Recuperar O-01…O-04 completos (sin datos ni criterio de acceptance vigente); calcular los indicadores en la app (dos definiciones divergentes y sin control de BOLA); mostrar ceros cuando no hay datos (un tablero mentiroso).
