# Plan de implementación del Sprint 5 a v0.2 (app piloto lista para la PYME)

Aprobado por el responsable el 2026-11-14. Complementa `PLAN_v0.1.0.md` (cierre de v0.1.0 en el Sprint 5). Los identificadores nuevos son [propuesto] hasta que el responsable los acepte en la Matriz. Plan de desarrollo v0.2 y Protocolo v0.2 aún no están en el repositorio: H3, C0 y la numeración de sprints del plan externo quedan «no verificado».

## Calendario (1 sprint = 5 días hábiles = 40 h; plan ≤ 32 h = 80 %)
| Sprint | Fechas (review al cierre) | Tema | Plan h |
|---|---|---|---|
| 5 | lun 16 – mar 17 nov (16 h; plan 14,0 = 87,5 %, por decisión del responsable el 2026-11-14: PL-28 adelantada usa la reserva) | Cierre v0.1.0, login real, ADR 0019 | 14,0 |
| 6 | mié 18 – mar 24 nov | Respaldo, privacidad, roles, spike GPU, ADR CSV | 30 |
| 7 | mié 25 nov – mar 1 dic | App de captura: acceso, máquinas, paros en línea y sin conexión | 32 |
| 8 | mié 2 – mar 8 dic | Modelo de lenguaje y trazas locales (holgura 6 h) | 26 |
| 9 | mié 9 – mar 15 dic | Alertas, diagnóstico, borradores y su edición (servidor) | 31 |
| 10 | mié 16 – mar 22 dic | Pantallas P4 y P5, modelo de riesgo, validación CSV | 31 |
| 11 | mié 23 – mar 29 dic | Importación CSV (P8), tablero P6, notificaciones P7, detalle de máquina | 29 |
| 12 | mié 30 dic – mar 5 ene 2027 | Endurecimiento y entrega **v0.2** | 32 |
| 13 | mié 6 – vie 8 ene 2027 (solo si se aprueban los Could) | RF-20 y RF-19 | 12 |

**v0.2 termina el martes 5 de enero de 2027** (sin los Could). Supuesto: no se descuentan festivos. Si se descuentan 24 y 25 de dic y 1 de ene, termina el viernes 8 de enero de 2027; con el Sprint 13, sube a 6 y 11 de enero respectivamente (Supuesto: cálculo con días hábiles, sin verificar festivos reales).

## Aclaraciones
- **PL-46:** no es un umbral solo ni un clasificador. Por el ADR 0013 (aceptado) C-05 hace **detección de anomalías** con un **umbral fijo como línea base**, y un modelo robusto solo la reemplaza si alerta antes y sin más falsas alarmas, evaluado con **partición temporal**. Una clasificación de falla exigiría paros etiquetados y lecturas históricas de la planta, que no existen (el CSV de RF-18 trae paros, no lecturas). Tareas: PL-46a línea base de umbral y su medición con el simulador (2 h), PL-46b función de partición temporal y evaluación (4 h; no existe aún en el código), PL-46c modelo robusto con prueba de atípicos (4 h; la técnica concreta la decide el ADR 0013 al ver datos: Supuesto), PL-46d integración como `ModeloDeRiesgo` (3 h). Límite: solo datos del simulador (ADR 0015).
- **Roles (D-33):** hoy la Matriz §6.1 tiene R-01 Admin., R-02 Jefe de mantenimiento, R-03 Compras, R-04 Técnico, R-05 Operador de plataforma. Se consolidan en **Administrador = R-01 + R-02 + R-03** y **Técnico = R-04**; R-05 sigue fuera de la PYME. **Conflicto:** DevSecOps/Matriz separan hoy quien gestiona usuarios (R-01) de quien aprueba (R-02, R-03); un Administrador único reúne ambas. Recomendación: aceptarlo para el piloto (PYME de 20 a 200 empleados), registrar el riesgo, mantener la bitácora de cada decisión y ADR 0021 [propuesto]. Afecta `nucleo_comun/roles.py`, `tests/matriz_de_acceso.py` (generado) y DESIGN.md.
- **Edición del borrador (D-34, revisa D-27):** solo `cantidad`, mientras esté `pendiente`; el monto se recalcula con el precio de `Repuesto` (por eso depende de PL-50); se marca `editado` para medir O-04 («% aprobados sin edición»); permisos R-02/R-03 (Administrador); R-04 y SA-02 no editan (P-S07 se amplía); `select_for_update` y 409 como en aprobar. H3 **no verificado** (Protocolo v0.2 ausente).

## Plan por sprint
Rojo → verde y una mutación en toda tarea de código. «Usuario» = lo ejecuta el responsable con Flutter.

### Sprint 5 (16 h; plan 12,0)
| Sprint | Tarea | ID | h | Depende de | Criterio de terminado |
|---|---|---|---|---|---|
| 5 | Resto de S5: filas de `owasp.md` y del plan (la etiqueta P-S06 ya está) | S5 | 0,5 | — | `pruebas/ci-local.sh --solo permisos,nucleo` en 0 |
| 5 | Una sola fuente del código de seguridad de los servicios; sustituye la guarda por hash | S2 | 1 | S5 | `infra/scripts/generar-seguridad.py --comprobar` en 0 y falla si una copia se edita, falta o sobra; núcleo 307 passed y 0 warnings. **Hecha el 2026-11-15 en local** (ADR 0023); el CI la ejecuta en su primera corrida |
| 5 | Verificación y aplicación a la pila (con tu go-ahead) | S6 | 2 | S7a | `ci-local.sh` y `--seguridad` en 0; `claves_de_servicio.sh`, `falsificacion_jwt.sh`, `aislamiento_bd.sh`, `p_s09_puertos.sh`, `p_s12_contenedores.sh` en 0 |
| 5 | `GET /api/v1/auth/yo/` (nombre, rol y PYME; DU-3), adelantada del Sprint 7 | PL-28 | 2 | — | `pruebas/ejecutar_nucleo.sh` en verde (210 passed, 9 xfailed); matriz de denegación y contrato actualizados. **Hecha el 2026-11-14** |
| 5 | ADR 0019 (LLM y trazas locales) y IDs nuevos en la Matriz | PL-21 | 1,5 | — | ADR en «propuesta» enlazado desde Matriz §7 |
| 5 | Servicio de acceso real contra `/api/v1/auth/token/` y `/auth/yo/`, tokens en almacén seguro (sin pantalla: P1 es PL-54) | PL-22 | 3 | PL-28 | `flutter test test/nucleo/sesion` (usuario) en verde |
| 5 | DT-50: reautenticación verificada | PL-23 | 2 | PL-22 | Contraseña mala falla; la mutación `Future.value(true)` la hace fallar |
| 5 | DT-51: el cierre llama al servidor y borra tokens | PL-24 | 2 | PL-22 | Prueba de widget (usuario) |

### Sprint 6 (30 h)
| Sprint | Tarea | ID | h | Depende de | Criterio de terminado |
|---|---|---|---|---|---|
| 6 | `respaldar.sh` cifrado y fuera del contenedor (DT-39) | PL-25 | 4 | S6 | Volcado cifrado por base; `pruebas/seguridad/respaldo.sh` en 0 **Hecha el 2026-11-14: `infra/scripts/respaldar.sh`; `pruebas/seguridad/respaldo.sh` en 0, 3 mutaciones la hacen fallar** |
| 6 | `restaurar.sh` y simulacro con los mismos conteos | PL-26 | 4 | PL-25 | Conteos iguales antes y después (P-S20 [propuesto]) **Hecha el 2026-11-14: `infra/scripts/restaurar.sh` (simulacro en un PostgreSQL desechable, 19 y 4 tablas con las mismas filas)** |
| 6 | Decidir RPO, RTO y retención (D-30) | PL-27 | 1 | — | D-30 decidida en Matriz §7 |
| 6 | Privacidad: mapa de datos, aviso, ARCO, retención | PL-34 | 3 | PL-27 | `docs/seguridad/privacidad.md` revisado por el responsable **Borrador escrito el 2026-11-14; falta la revisión del responsable y D-30** |
| 6 | Puerta de datos reales: lista y `pruebas/datos_reales/puerta.sh` | PL-80 | 3 | PL-25 | El script lista cada condición como cumple/falta y sale distinto de 0 si falta alguna **Hecha el 2026-11-14: `pruebas/datos_reales/puerta.sh` (hoy cerrada: 6 de 8 condiciones faltan)** |
| 6 | Spike: GPU desde Podman sin root | PL-35 | 4 | D-32 | Contenedor sin root lista la GPU; comando y salida en el ADR 0019 **Parcial (2026-11-22): RTX 4050 6141 MiB / 5300 libres, Podman 6.2 rootless; sin toolkit ni CDI; ver ADR 0019; espera D-32** |
| 6 | Candidatos de modelo y licencia (citada de su fuente) | PL-36 | 2 | PL-35 | **Parcial (2026-11-22):** Qwen2.5-7B y Mistral-7B v0.3 = apache-2.0 (fuentes en ADR 0019); cuantización y carga en 6 GiB no verificadas |
| 6 | Roles: ADR 0021, Matriz §6.1 y generador (D-33) | PL-79a | 3 | — | `generar_matriz_de_acceso.py --comprobar` en 0 con dos roles **Hecha el 2026-11-14: ADR 0021 por aprobar, Matriz §6.1 con tres roles y generador en 0** |
| 6 | Roles: enum, migración de datos y matriz de denegación | PL-79b | 4 | PL-79a | `nucleo/tests/test_matriz_de_denegacion.py` en verde; migración reversible; mutación: dar a Técnico una acción de Administrador falla la prueba **Hecha el 2026-11-14: enum, migración `cuentas.0003`, matriz de denegación; núcleo 191 passed y 9 xfailed; `roles_y_migraciones.sh` en 0; dos mutaciones fallan las pruebas. **Sin aplicar a la pila**** |
| 6 | ADR 0020: importación CSV y columnas | PL-30 | 2 | PL-21 | ADR en «propuesta»; esquema en `docs/contratos/` **Borrador del ADR 0020 escrito el 2026-11-14; por aprobar (D-31)** |

### Sprint 7: app de captura (32 h; sin holgura sobre el plan)
| Sprint | Tarea | ID | h | Depende de | Criterio de terminado |
|---|---|---|---|---|---|
| 7 | `GET /api/v1/borradores/` filtrado por PYME y rol | PL-29 | 2 | PL-79b | P-S02: otra PYME no ve borradores |
| 7 | P1: pantalla de acceso, bloqueo con `Retry-After` (DU-2) | PL-54 | 3 | PL-22, PL-28 | Prueba de widget (usuario) |
| 7 | P2: lista de máquinas | PL-55 | 3 | PL-28 | Prueba de widget (usuario) |
| 7 | Paros servidor: crear y listar (RF-05) | PL-57a | 4 | PL-79b | P-U03: fin anterior al inicio rechazado; P-S02 en paros |
| 7 | Paros servidor: cerrar y corregir (R-02 corrige) con bitácora | PL-57b | 3 | PL-57a | Cierre doble acepta el primero; la corrección escribe bitácora |
| 7 | P3 app: formulario «Registrar paro» | PL-57c | 4 | PL-57a, PL-54 | Prueba de widget (usuario) |
| 7 | P3 app: lista y «Cerrar paro» | PL-57d | 3 | PL-57b, PL-57c | Prueba de widget (usuario) |
| 7 | RF-13 servidor: lote idempotente (hoy 501) | PL-58 | 4 | PL-57a | Reenviar el mismo lote dos veces no duplica (P-I05) |
| 7 | RF-13 app: cola local cifrada y reintento (solo Android) | PL-59 | 4 | PL-58, PL-57c | P-U07 y P-E03 (usuario, dispositivo) |

### Sprint 8: modelo y trazas locales (26 h; holgura 6 h sobre el plan, 14 h con la reserva)
| Sprint | Tarea | ID | h | Depende de | Criterio de terminado |
|---|---|---|---|---|---|
| 8 | Quadlet de inferencia, red interna, sin puertos al host | PL-37 | 4 | PL-35, PL-36 | `p_s09_puertos.sh` y `montajes_de_claves.sh` en 0 |
| 8 | Adaptador `ModeloDeLenguaje` local | PL-38 | 4 | PL-37 | `tests/contrato/` de ms-agentes en verde |
| 8 | Langfuse autoalojado (Quadlet) | PL-39 | 4 | PL-21 | **Parcial (2026-11-22):** LICENSE MIT Expat fuera de `ee/` (fuente en ADR 0019); dependencias y arranque sin verificar |
| 8 | Adaptador `Trazador` a Langfuse | PL-40 | 3 | PL-39 | Prueba de contrato; cada ejecución deja traza |
| 8 | Medición de carga con plantas simuladas | PL-41 | 4 | PL-38 | Informe con latencia y concurrencia medidas |
| 8 | SA-02 solo a la red interna (DT-47) | PL-42 | 4 | PL-39 | P-S19: conexión a host externo falla |
| 8 | RNF-06: sin datos personales en trazas, extremo a extremo | PL-43 | 3 | PL-40 | `test_privacidad.py` ampliado en verde |

### Sprint 9: alertas, diagnóstico y borradores, servidor (31 h)
| Sprint | Tarea | ID | h | Depende de | Criterio de terminado |
|---|---|---|---|---|---|
| 9 | Alertas: modelo y endpoint interno real (DT-16) | PL-44 | 4 | PL-79b | Sustituye el 501 |
| 9 | Disparo programado del cálculo (DT-23, ADR 0014) | PL-45 | 3 | PL-44 | Alerta ≤ 60 s tras el cálculo (CQ-03) |
| 9 | Lectura de alertas y diagnóstico persistido | PL-47 | 4 | PL-44 | P-S02 en alertas |
| 9 | `Componente` y `Repuesto` con precio (DT-18) | PL-50 | 4 | — | Migración reversible; `roles_y_migraciones.sh` en 0 |
| 9 | T-03 historial de paros | PL-48 | 3 | PL-47, PL-57a | `xfail` de T-03 a verde |
| 9 | T-04 catálogo de repuestos | PL-49 | 3 | PL-50 | `xfail` de T-04 a verde |
| 9 | T-05 crear borrador con límite de monto | PL-51 | 4 | PL-50, PL-48 | P-S06 completo |
| 9 | Ninguna herramienta decide (cierra P-S06) | PL-52 | 2 | PL-51 | P-S06 sin «parcial» |
| 9 | Editar la cantidad de un borrador (D-34) | PL-84 | 4 | PL-50 | R-04 y SA-02 sin efecto (P-S07); 409 al editar uno decidido; monto recalculado; marca `editado`; bitácora |

### Sprint 10: pantallas P4 y P5, modelo de riesgo y validación CSV (31 h)
| Sprint | Tarea | ID | h | Depende de | Criterio de terminado |
|---|---|---|---|---|---|
| 10 | P4 app: alerta y diagnóstico (estados «en proceso», «sin evidencia», «incompleto») | PL-82 | 4 | PL-47, PL-38 | Prueba de widget (usuario) |
| 10 | P5 app: lista, detalle, aprobar y rechazar | PL-83 | 4 | PL-29, PL-84 | Prueba de widget (usuario); sin botones de decisión para Técnico |
| 10 | P5 app: editar cantidad | PL-85 | 2 | PL-83 | Prueba de widget (usuario) |
| 10 | P2: nivel de riesgo y decisión DU-1/DU-4 | PL-56 | 3 | PL-47 | Decisión registrada |
| 10 | Icono de riesgo Alto (DT-53) | PL-62 | 1 | PL-56 | DESIGN.md y código coinciden |
| 10 | PL-46a: línea base de umbral y su medición con el simulador | PL-46a | 2 | — | Medición registrada |
| 10 | PL-46b: partición temporal y evaluación | PL-46b | 4 | PL-46a | Prueba sin fugas entre entrenamiento y validación |
| 10 | PL-46c: modelo robusto de anomalías | PL-46c | 4 | PL-46b | Pico aislado no cruza el umbral; rampa sostenida sí |
| 10 | PL-46d: integración como `ModeloDeRiesgo` | PL-46d | 3 | PL-46c | `tests/contrato/test_modelo_de_riesgo.py` en verde |
| 10 | RF-18 dominio de validación del CSV (puro) | PL-31 | 4 | PL-30 | P-U11 [propuesto]; mutaciones por regla **Hecha el 2026-11-14 (adelantada del Sprint 10): `nucleo/aplicaciones/paros/importacion.py`, 62 pruebas (`test_validacion_del_csv.py`), 16 mutaciones las hacen fallar; núcleo sin regresiones. Límites provisionales: 1 MiB y 5 000 filas [meta propuesta]** |

### Sprint 11: importación, tablero, avisos y detalle (29 h)
| Sprint | Tarea | ID | h | Depende de | Criterio de terminado |
|---|---|---|---|---|---|
| 11 | RF-18 endpoint con vista previa y confirmación (Administrador) | PL-32 | 4 | PL-31, PL-79b | P-I06 [propuesto]; una entrada de bitácora por carga **Hecha el 2026-11-14: `POST /api/v1/paros/importar/` (multipart; sin `huella` previsualiza, con la `huella` confirma), solo Administrador; núcleo 277 passed y 9 xfailed; 9 mutaciones las hacen fallar; el proxy admite 2 MB solo en esa ruta. Sin aplicar a la pila** |
| 11 | Pruebas de seguridad del CSV | PL-33 | 3 | PL-32 | P-S18: fórmulas, tamaño, codificación, `pyme` en el archivo, duplicados **Hecha el 2026-11-14: `nucleo/tests/test_importacion_csv_seguridad.py`, 29 pruebas; 9 mutaciones las hacen fallar** |
| 11 | P8 app: importar historial de paros (propuesto en DESIGN.md) | PL-81 | 4 | PL-32 | Prueba de widget (usuario); DESIGN.md actualizado |
| 11 | RF-10 tablero (servidor) | PL-63 | 4 | PL-44, PL-57a | P-U05: igual al cálculo manual |
| 11 | P6 app: tablero | PL-64 | 4 | PL-63 | Prueba de widget (usuario) |
| 11 | RF-12 notificaciones (servidor) | PL-65 | 3 | PL-44 | P-I03: solo la misma PYME y rol |
| 11 | P7 app: notificaciones | PL-66 | 3 | PL-65 | Prueba de widget (usuario) |
| 11 | RF-14 reducido: detalle de máquina con historial de paros y alertas (D-29) | PL-67 | 4 | PL-47, PL-57a | `GET` detalle; P-S02; contrato regenerado |

### Sprint 12: endurecimiento y entrega v0.2 (32 h)
| Sprint | Tarea | ID | h | Depende de | Criterio de terminado |
|---|---|---|---|---|---|
| 12 | Accesibilidad mínima (WCAG 2.2, DESIGN.md) | PL-61 | 3 | PL-83, PL-82 | Pruebas de `Semantics` y contraste (usuario) |
| 12 | Precisión de alertas frente al historial (O-01) | PL-71 | 3 | PL-46d, PL-32 | Informe con su límite (solo simulador) |
| 12 | TLS interno (DT-08) y certificado real (DT-11) | PL-72 | 4 | PL-39 | `cabeceras_del_proxy.sh` y prueba de TLS en 0 |
| 12 | OWASP ZAP (D-21) | PL-73 | 4 | PL-72 | Informe sin altos |
| 12 | `check --deploy`, límites de recursos (DT-05, DT-10) | PL-74 | 4 | — | `manage.py check --deploy` limpio. **`X-Request-ID` (DT-07) adelantado y hecho el 2026-11-18 en `area/observabilidad` (ADR 0024)** |
| 12 | Puerto 443/8443 (D-19) e instalación desde cero (CQ-10) | PL-75 | 3 | — | `infra/scripts/instalar.sh` en entorno limpio |
| 12 | Prueba de usabilidad (CQ-04, P-E01) | PL-76 | 4 | PL-85, PL-57d | Informe con usuarios del segmento (Supuesto) |
| 12 | Runbook del piloto y simulacro con datos importados | PL-77 | 3 | PL-26, PL-32 | Restauración probada |
| 12 | Verificación final y etiqueta v0.2 | PL-78 | 4 | todas | `ci-local.sh --seguridad` en 0; `puerta.sh` en 0; CQ-01 = 1,00 |

### Sprint 13 (Could; solo si se aprueba)
| Sprint | Tarea | ID | h | Depende de | Criterio de terminado |
|---|---|---|---|---|---|
| 13 | RF-20: costo estimado por paro (horas × costo por hora, D-18) | PL-68 | 4 | PL-63 | P-U12: igual al cálculo manual; muestra la fórmula |
| 13 | RF-19: recordatorio preventivo, servidor | PL-69 | 4 | PL-65 | P-U13 |
| 13 | RF-19: app | PL-70 | 4 | PL-69 | Prueba de widget (usuario) |

Corte MoSCoW si falta capacidad (primero sale): RF-19, RF-20, RF-14 reducido, notificaciones (P7). Nunca salen las pruebas de seguridad, DT-50/51, DT-39 ni la puerta de datos reales. RF-15 queda fuera de v0.2; RF-16 y RF-17 también.

## Puerta de datos reales
Condiciones mínimas antes de importar el historial de una planta (RF-18 con datos reales). `pruebas/datos_reales/puerta.sh` (PL-80) las comprueba; no se importa si alguna falta.

| # | Condición | Se cumple en |
|---|---|---|
| 1 | v0.1.0 aplicado y verificado en la pila (migraciones, claves, imágenes) | Sprint 5 (S6) |
| 2 | Respaldo cifrado fuera del contenedor y restauración con los mismos conteos (DT-39) | Sprint 6 (PL-25, PL-26) |
| 3 | RPO, RTO y retención decididos; aviso de privacidad y derechos ARCO (D-30) | Sprint 6 (PL-27, PL-34) |
| 4 | Roles Administrador y Técnico con matriz de denegación probada | Sprint 6 (PL-79) |
| 5 | Aislamiento por PYME probado en paros (hecho), alertas y borradores | Sprint 9 (PL-47, PL-29) |
| 6 | Importación CSV con vista previa, tope, idempotencia y P-S18 en verde | Sprint 11 (PL-32, PL-33) |
| 7 | Sin datos personales en trazas ni hacia el modelo (RNF-06) | Sprint 8 (PL-43) |
| 8 | Certificado del proxy válido (no autofirmado) o riesgo de HTTP interno aceptado por escrito (D-35) | Sprint 12 (PL-72) o D-35 antes de la primera carga |

**Cumplida al cierre del Sprint 11 (martes 29 de diciembre de 2026)** con la condición 8 resuelta por D-35, y completa al cierre del Sprint 12. Opción para adelantarla: usar parte de la holgura del Sprint 8 para PL-32 y PL-33, pero eso la consume.

## Respuestas a las preguntas
1. **Bloqueante antes de credenciales reales:** DT-50 (`app/lib/nucleo/sesion/estados.dart:133`: reautenticar devuelve `true`), DT-51 (`cascaron.dart:164`: el cierre no borra tokens) y la ausencia de login; además aplicar v0.1.0 a la pila (S6). Se resuelven en el Sprint 5.
2. **No caben en el Sprint 5** (12,0 de 12,8 h ya ocupadas por cierre v0.1.0, login y ADR). Salen del Sprint 5 las propuestas, no una historia Must: RF-18 va al 6/10/11, RF-14 reducido al 11, RF-20 y RF-19 al 13 (Could), RF-15 sale de v0.2.
3. **Amenazas del CSV:** inyección de fórmulas, DoS por tamaño, codificación, `pyme` o columnas ajenas, duplicados, texto no confiable en `causa` (LLM01). Mitigación: solo CSV, esquema cerrado, `pyme` del token, tope de bytes y filas, vista previa y confirmación, idempotencia, prefijo `'` ante `= + - @`, transacción y bitácora. P-S18.
4. **Arquitectura con LLM local:** E-01 y E-02 pasan de externos a internos (inferencia con GPU y Langfuse autoalojado); SA-02 sale solo a la red interna. **ADR 0019 [propuesto]**; ADR 0020 (CSV) y ADR 0021 (roles) también [propuesto]; el 0017 y el 0018 siguen reservados.
5. **Antes de datos reales:** la puerta de datos reales de arriba.
6. **Qué confirma o refuta cada cambio** (umbrales: Supuesto, los fija el Protocolo v0.2, aún ausente): RF-18, % de paros importados sin corrección y MTBF/MTTR igual al cálculo manual; RF-19, recordatorios atendidos a tiempo frente al calendario previo; RF-14, tiempo para hallar el historial frente a Excel o papel; RF-15, uso de fichas (el pretotipo ya apunta a refutarlo; no verificable en el repositorio); RF-20, máquinas con costo por hora capturado y decisiones que lo citan.

## Decisiones pendientes
| Decisión | Opciones | Recomendación | Fecha límite |
|---|---|---|---|
| D-32 Servidor con GPU disponible | Sí, con acceso del responsable; no (CPU o proveedor externo) | Confirmar hardware y acceso antes del spike; si no hay GPU, reabrir D-05 | **2026-11-17** (antes de PL-35, 2026-11-18) |
| D-28 Modelo y trazas locales (cierra D-05) | Local + Langfuse; proveedor externo | Local + Langfuse (ADR 0019) | 2026-11-17 |
| D-33 Consolidar roles en Administrador y Técnico | Consolidar; mantener R-01…R-04 | Consolidar con riesgo registrado | 2026-11-18 (antes de PL-79a) |
| D-34 Editar solo la cantidad del borrador | Cantidad; cantidad y repuesto | Solo cantidad | Antes del Sprint 9 |
| D-30 RPO, RTO y retención | Por fijar | Fijarlos en el Sprint 6 | 2026-11-19 |
| D-31 Formato de importación | Solo CSV; CSV y xlsx | Solo CSV | 2026-11-20 |
| D-29 Alcance de RF-14 | Con n.º de serie y hash; reducido | Reducido | Antes del Sprint 11 |
| D-35 HTTP interno hasta el Sprint 12 | Aceptar por escrito; adelantar TLS | Aceptar si es un solo servidor | Antes de la primera carga real |
| D-18 Costo por hora | Capturado por la PYME; tarifa de referencia | Capturado | Antes del Sprint 13 |

## Riesgos
| Riesgo | Prob. | Impacto | Respuesta |
|---|---|---|---|
| Sin GPU o inaccesible desde Podman sin root | Media | Alto | D-32 antes del spike; plan B CPU o reabrir D-05 |
| Licencia del modelo no apta | Media | Alto | PL-36 antes de PL-37 |
| Sprint 7 sin holgura (32 de 32 h plan) | Alta | Medio | La reserva de 8 h cubre; si se agota sale PL-59 (offline) al Sprint 8, que tiene 6 h de holgura |
| Administrador único reúne gestión y aprobación | Media | Medio | Bitácora de cada decisión; riesgo registrado en ADR 0021 |
| Sin datos reales de lecturas; el modelo se evalúa solo con simulador | Alta | Alto | Declarar el límite (ADR 0015); PL-71 lo informa |
| Flutter no instalado aquí | Alta | Alto | El usuario ejecuta las pruebas; nada de app se marca hecho sin su resultado |
| Estimaciones sin velocidad histórica | Alta | Medio | Medir horas reales y recalcular tras el Sprint 6 |
| Aplicar a la pila viva sin confirmación | Baja | Alto | S6 y PL-72 piden tu confirmación |

## Documentación a actualizar
`docs/PLAN_v0.2.md` (nuevo, este plan); `docs/MATRIZ_TRAZABILIDAD.md` §4, §6.1, §7 y §8 (RF-18…RF-20, HU-20…HU-22, D-28…D-35, roles); `docs/adr/` 0019, 0020 y 0021 en «propuesta»; `DESIGN.md` §8 (P8 propuesto, roles y navegación); `docs/deuda-tecnica.md` (DT-39, 47, 50, 51, 53); `docs/seguridad/owasp.md` (P-S18…P-S20, P-S06) y nuevo `docs/seguridad/privacidad.md`; `docs/arquitectura/c4.md`, `seguridad-por-diseno.md`, `devops.md`; `docs/PLAN_v0.1.0.md` §4; `docs/10_11_2026_auditoría.md` §3 y §11.

## Demo del piloto con datos falsos (2026-11-20)

Demo consultable de P1 a P6 con el servidor real y datos sembrados; **no es una PYME real**. El runbook, las cuentas y el guion están en `docs/operacion/demo.md`.

| Pieza | Estado |
|---|---|
| Modelos y endpoints de consulta (máquinas, paros, alertas, borradores, tablero) | Hechos en `demo/piloto`; 373 pruebas del núcleo y 172 de la app en verde |
| Semilla idempotente `sembrar_demo` con `--reset` | Hecha; dos ejecuciones no cambian los conteos |
| Pantallas P2, P3, P4, P5 (lista, detalle y **Aprobar**) y P6 | Hechas; pruebas de widget en verde |
| Contrato OpenAPI | Regenerado con los endpoints nuevos |
| Aplicación a la pila viva | **Pendiente de confirmación escrita**; no se ha migrado ni sembrado la pila |
| P7, P8, sin conexión, registro/cierre de paros, IA real y notificaciones | Fuera del alcance de la demo |
| Nivel de riesgo (DU-4) | Provisional: alto desde el umbral, medio desde el 72 % del umbral, bajo el resto |

Dos desviaciones conscientes, ambas marcadas en el código: «ver máquinas/paros/borradores» se deriva de las acciones de la Matriz §6.1 que ya las necesitan [Supuesto], y P5 usa la aprobación real existente (sin edición de cantidad, D-34).

## Supuestos
- El sprint review del 2026-11-17 cierra el Sprint 5; sin trabajo en fin de semana; 1 persona × 8 h; sin velocidad histórica.
- Festivos no descontados (ver calendario).
- No verificado: Plan de desarrollo v0.2, Protocolo v0.2, H3 y el pretotipo (solo conteos del responsable) no están en el repositorio.
- Verificado el 2026-11-10: 513 pruebas pasan (190 + 102 + 81 + 135 + 5); 46 de Dart sin ejecutar. Hoy se reejecutó ms-agentes (135 + 15 xfailed) y el lint. Trivy (09-nov) y pip-audit (08-nov) son anteriores a S2–S4.
- Las dependencias de Langfuse y la licencia del modelo se verifican en PL-39 y PL-36.
- Identificadores nuevos [propuesto]: RF-18…20, HU-20…22, D-28…35, ADR 0019…0021, P-S18…20, P-U11…13, P-I06, P-E04, P8, PL-21…PL-85 (PL-46a…d, PL-57a…d, PL-79a/b). Ninguno reutiliza uno existente.
