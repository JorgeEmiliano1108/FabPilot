# Informe de estado: lo desarrollado y la deuda técnica (2026-11-06)

Lectura del código y de la documentación al **2026-11-06**, sin commits desde el 2026-11-04. Las pruebas **no se volvieron a ejecutar** para este informe; los resultados citados son los de `pruebas/ci-local.sh` del 2026-11-04. La fuente de verdad de la deuda es `deuda-tecnica.md`; este documento la resume y la contrasta con el código.

## 1. Resumen

- El **backend** tiene un esqueleto sólido y probado; la **lógica de negocio** es mínima.
- La **app Flutter** es un esqueleto: las siete pantallas son marcadores de 14 líneas.
- La **base de seguridad** es buena (aislamiento por PYME, bitácora inmutable en la base, contenedores sin privilegios), pero hay brechas graves, descritas en la sección 4.
- La **documentación** tiene 61 desajustes con el código (9 de severidad alta) que todavía no están registrados como deuda.
- El **registro de deuda** tiene 44 ítems: 38 abiertos, 3 parciales, 2 bloqueados y 1 hecho (DT-02).
- Frente a la regla de liberación de v0.1.0 (Matriz §4.3), **ningún criterio se cumple hoy**.

## 2. Lo desarrollado

| Componente | Estado | Qué hay |
|---|---|---|
| C-03 núcleo (Django) | Parcial | Autenticación JWT (token y refresh), máquinas de solo lectura, paros, bitácora de solo inserción a nivel de base, filtro obligatorio por PYME, 5 modelos, 7 migraciones, contrato OpenAPI. La sincronización de paros y las alertas internas responden 501 |
| C-06 telemetría | Base hecha | Ingesta con token por dispositivo (422 fuera de esquema, 403 con token ajeno), consulta de lecturas, registro de rechazos, migraciones con Alembic, contrato de puertos con adaptadores de memoria y PostgreSQL |
| C-05 predicción | Parcial | `GET /riesgo`, caso de uso `EvaluarMaquina`, modelo placeholder que devuelve 0.0. Nada dispara el cálculo |
| C-04 agentes | Parcial | `POST /diagnosticos`, grafo LangGraph AG-01 a AG-04, herramientas T-01 a T-05, topes de RNF-07, enmascarado de datos personales (RNF-06), ninguna herramienta puede decidir. T-03, T-04 y T-05 no tienen endpoint en C-03 y no hay proveedor de modelo de lenguaje |
| C-09 simulador | Base hecha | Generador con semilla fija, CLI y cliente TLS |
| C-01 app | Esqueleto | Tema Material 3 con los tokens de `DESIGN.md`, navegación por rol, estados globales, cliente HTTP, sesión, base local Drift cifrada y lógica de sincronización (sin conectar a la interfaz). Pantallas vacías |
| Infraestructura | Base hecha | 8 unidades Quadlet, 5 redes, secretos de Podman, Nginx, dos PostgreSQL, contenedores sin root |
| Pruebas | Base hecha | `ci-local.sh`, import-linter con prueba negativa P-U06, P-S09, P-S12 y aislamiento de bases |
| Documentación | Amplia | Matriz, `DESIGN.md`, 16 ADR (11 aceptadas, 4 propuestas, 1 riesgo aceptado), documentos de arquitectura, calidad y 4 contratos |

Volumen aproximado (líneas versionadas, incluyen pruebas y documentación): app 4 215 (1 696 generadas), ms-agentes 1 966, ms-telemetria 1 289, núcleo 1 284, ms-prediccion 954, simulador 160, infraestructura 446, pruebas 222, documentación 2 467. Historial: 41 commits.

## 3. Evidencia de calidad

| Paquete | Funciones de prueba | Resultado del 2026-11-04 |
|---|---|---|
| núcleo | 37 | 40 passed, 9 xfailed |
| ms-telemetria | 49 | 75 passed |
| ms-prediccion | 38 | 51 passed |
| ms-agentes | 80 | 105 passed, 15 xfailed |
| simulador | 5 | 5 passed |
| app | 46 | **sin ejecutar** (Flutter no está instalado en el entorno de revisión) |

Además: los contratos de `docs/contratos/` coinciden con lo generado, los tres contratos de import-linter de cada servicio pasan y la prueba negativa P-U06 detecta una importación prohibida. Del catálogo de 35 pruebas P-* de la Matriz, 20 tienen referencia en algún archivo de prueba. El cifrado local nunca se probó en un dispositivo. De las 16 rebanadas del plan de arquitectura, 7 están hechas.

## 4. Deuda técnica

Prioridad de los 44 ítems: 18 altas, 24 medias y 2 bajas.

### Dos riesgos de seguridad graves

1. **Claves de firma compartidas entre servicios.** Los tokens usan HS256: quien puede verificar un token tiene la misma clave que sirve para emitirlo. `ms-telemetria` monta las claves de SA-01, SA-02 y SA-03; `django` y `ms-prediccion`, las de SA-02 y SA-03; `ms-agentes`, las de SA-01 y SA-02. Un servicio comprometido puede hacerse pasar por otra cuenta y elegir la PYME. El principio de mínimo privilegio entre servicios no se cumple hoy. Opción recomendada: firma asimétrica (una clave privada por servicio y claves públicas para verificar), que exige un ADR 0006 nuevo.
2. **La app acepta cualquier contraseña al reautenticar.** `CapaDeSesionVencida` se monta sin verificador y su respaldo devuelve verdadero; además, el cierre de sesión no borra los tokens del almacén seguro.

### Otras deudas de severidad alta

- La red `borde` permite salida a internet y la usan el proxy y el simulador; la documentación dice que solo C-04 sale.
- La lista de hosts permitidos de C-04 (ADR 0009) no existe.
- La bitácora no tiene escritor: ningún código la rellena, aunque `owasp.md` y `calidad/` la dan por implementada.
- El proxy publica el puerto 8443 y varios documentos dicen 443.
- Sin cabeceras de seguridad en Nginx, sin límite de intentos de inicio de sesión ni rotación de refresh, sin `X-Request-ID` (DT-04 a DT-07).
- Cadena de suministro: 6 de 8 imágenes sin digest, sin SBOM, sin `pip-audit`, sin escaneo programado (DT-09, DT-40, DT-41).
- Integridad: sin transacciones en el núcleo, sin control de concurrencia y sin respaldo ni restauración (DT-37 a DT-39).
- Accesibilidad: sin pruebas de WCAG 2.2 AA y los iconos de riesgo Bajo y Alto comparten forma (falla el criterio 1.4.1).
- Gobierno del repositorio: `CLAUDE.md` desfasado, 8 commits sin publicar y DT-01 afirma que el remoto está vacío, lo cual es falso.

### Desajustes entre documentación y código

La auditoría del 2026-11-04 (tres auditores en paralelo) encontró 61 desajustes, unos 48 únicos, con 9 de severidad alta (las anteriores). Siguen sin registrarse como DT-45 en adelante. Dos correcciones propias: DT-20 dice 6 pantallas y son 7; DT-01 dice que el remoto está vacío y no lo está.

## 5. Frente a la regla de liberación de v0.1.0

| Criterio | Estado |
|---|---|
| CQ-08: 0 hallazgos críticos o altos y 0 secretos | No cumple: Semgrep, gitleaks y Trivy nunca se ejecutaron; P-S11 y P-S13 sin prueba |
| CQ-06: rechazo entre PYMES | Parcial: máquinas y paros sí; alertas, órdenes y tablero no existen |
| CQ-07: intentos no autorizados rechazados | No cumple: no hay órdenes ni aprobaciones |
| CQ-01 = 1.00: historias Must aceptadas | No alcanzable el 12 de noviembre: HU-05 a HU-10 dependen de D-05 y del núcleo de órdenes |

## 6. Recomendación

1. Corregir ya, sin decisiones: bajar a «Parcial» u «Objetivo» los estados falsos de la documentación, arreglar las referencias rotas y registrar los desajustes como DT-45 en adelante.
2. Decisiones del responsable: firma asimétrica de los tokens, destino de la red `borde`, puerto 443 u 8443, plazo y alcance del 12 de noviembre, ADR 0016, 0003, 0006 y 0010, y alerta por ciclo o por episodio.
3. Después: pruebas de coherencia entre documentación y código en el CI, ola de seguridad, transacciones y respaldo.
4. Acciones del responsable: publicar los commits pendientes y probar la app en un entorno con Flutter.
