# Valores supuestos: decididos, con razón y fecha de revisión

Estado: aceptada (2026-12-19). Cierra la decisión de la Fase C del plan (DT-21, DT-26, DT-61, DT-72, DT-87, DT-110).

**Contexto.** Varias constantes nacieron como `[Supuesto]` sin fuente. Un supuesto sin dueño ni fecha de revisión se vuelve una promesa
implícita. Esta decisión no inventa fuentes: fija cada valor como una **decisión de ingeniería** con su razón y el hecho que obligaría a
revisarla. Donde la revisión exige datos que aún no existen, la fila de deuda sigue abierta y dice cuál es ese dato.

**Decisión.**

| Valor | Dónde | Decisión y razón | Se revisa cuando |
|---|---|---|---|
| `MAX_VALORES = 32` | C-06 `dominio/modelos.py` | Acota el tamaño de una Lectura (A04:2025, API4:2023). El modelo usa 2 variables; 32 deja un margen de 16 veces sin permitir cargas arbitrarias. | Se defina el esquema de condición (D-T4) o una máquina real exceda 32 variables. |
| `FUTURO_TOLERADO = 5 min` | C-06 `dominio/modelos.py` | Tolerancia de reloj del mismo orden que la de RF-13. Una Lectura del futuro no es puntuable y falsea la ventana. | El primer dispositivo real muestre una deriva de reloj mayor. |
| `EDAD_MAXIMA_DE_LECTURA = 30 días` (decidido el 2026-12-21, DT-68) | C-06 `dominio/casos_de_uso.py` | Misma ventana que la de consulta: cubre cortes de red de semanas y no deja rellenar historial antiguo. Se ajusta con `LECTURA_EDAD_MAXIMA_DIAS`, p. ej. para una carga histórica por CSV. | Un cliente necesite importar meses de historial (entonces, una vía de carga aparte). |
| `LIMITE_MAXIMO_FILAS = 5000` | C-06 `dominio/casos_de_uso.py` | Tope de una consulta; los clientes lo piden explícitamente (`LIMITE_DE_LECTURAS`, DT-27) en vez de heredar el corte silencioso de 1000. | Una ventana de 6 h supere 5000 Lecturas por máquina. |
| `MAX_TOKENS = 20_000` | C-04 `dominio/limites.py` | RNF-07 pide «un tope» sin cifra; 20 000 cubre un diagnóstico de 9 pasos con holgura y acota el gasto (LLM10:2025). Cada llamada además tiene su tope (300 tokens, 15 s; DT-60). | Se mida el consumo real del tier de producción. |
| Condiciones de T-03 y T-04 (DT-26) | C-03 `internos/catalogo.py` | T-03: paros con `inicio >= desde`, más recientes primero. T-04: palabras de 4 o más letras de la causa, sin distinguir mayúsculas, sobre el catálogo de la PYME. Son el contrato vigente; HU-06 y HU-07 no los contradicen. | HU-06 o HU-07 definan otra condición. |

**DT-61 (búsqueda de T-04 por texto del modelo).** Se acepta el riesgo residual, con tres controles verificados: `causa_probable` se sanea
(300 caracteres, sin enlaces ni etiquetas), la búsqueda se corta en 80 caracteres y queda dentro del catálogo de la PYME, y el repuesto
elegido debe estar entre los candidatos (LLM05). Buscar por identificador de catálogo exigiría que el grafo conozca el catálogo antes de
diagnosticar, un cambio de contrato de T-04 que no se justifica hoy. La fila sigue **Parcial** hasta que se decida ese cambio con datos.

**DT-72 (`EdDSA` frente a `Ed25519`, RFC 9864).** Se mantiene `EdDSA`. PyJWT 2.15.1 no ofrece `Ed25519` como `alg`; cambiar emisores y
verificadores a la vez sin soporte rompería la verificación en los cinco servicios. Se revisa al salir una versión estable de PyJWT que lo
admita; hasta entonces la fila sigue abierta y el riesgo es de conformidad, no de seguridad (la curva y la firma son las mismas).

**DT-87 (intervalo de 180 días).** No se decide aquí: es una promesa de producto y su criterio exige a un dueño de producto con el primer
cliente real. Sigue **Abierta** con su dueño y disparador de revisión (`docs/operacion/intervalo-de-mantenimiento.md`).

**DT-110 (fecha del paro en la cita).** Sí: la cita de un paro lleva `fecha` (inicio, ISO 8601 en UTC). Responder «¿hace cuánto fue el
paro?» necesita la fecha como evidencia. `CitaDeConversacion` gana `fecha` (vacía en las demás citas); el contrato OpenAPI no cambia
porque el esquema de la conversación no está en él, y el núcleo guarda las citas sin transformarlas.

**Consecuencias.** DT-21 pasa a Parcial: los cuatro valores del código quedan decididos; la cifra de la línea base y las de anticipación
y falsas alarmas del ADR 0013 siguen sin medir (DT-25). DT-26 y DT-110 se cierran. DT-61, DT-72 y DT-87 conservan su estado con la
decisión registrada.
