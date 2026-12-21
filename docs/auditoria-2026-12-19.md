# Auditoría del código y la documentación · 2026-12-19

Rama `dt22-problem-json-utc`. Método de `skills-main/`:
- `improve-codebase-architecture`: profundidad, costuras, prueba del borrado.
- `diagnose`: reproducir, hipótesis, prueba roja.
- `grill-with-docs`: el documento contra el código.

Cada cifra sale de un comando ejecutado hoy. Lo que no se ejecutó se dice.

## 1. Estado medido

| Verificación | Resultado |
|---|---|
| Núcleo (`pruebas/ejecutar_nucleo.sh`) | 936 pasadas, cobertura de ramas 92,34 % (umbral 91), sin avisos |
| Servicios | ms-telemetria 110, ms-prediccion 129, ms-agentes 245 (1 omitida), ms-conocimiento 31, ms-ingesta 21 |
| Librería de seguridad | 72 pasadas; las 33 copias coinciden con la fuente |
| App | `flutter analyze` sin problemas; `flutter test` 692 pasadas |
| Tipos, arquitectura, lint | `tipos.sh` en orden; import-linter 4 contratos sin romper; `lint.sh` en orden |
| Contratos y trazabilidad | 4 contratos congelados sin deriva; 34 requisitos trazados; backlog sin contradicciones |
| Cadena de suministro | Versiones únicas; imágenes por digest; Trivy sin hallazgos CRITICAL/HIGH corregibles en las 8 imágenes |
| TLS | `handshake_tls.sh` 6/6 hojas |
| Pila viva | 10 contenedores sanos; `smoke_test.sh` en orden |
| Flujo de datos vivo | C-09 → C-06 → C-05 → C-03 (alerta) → C-04 (NIM) → C-03 (`POST /diagnosticos/` 201) |

**Registro de deuda (118 filas):**

| Estado | Filas |
|---|---|
| Hecha | 76 |
| Parcial | 22 |
| Abierta | 17 |
| En curso, Preparada o Bloqueada | 3 |

Sin hacer quedan 12 de prioridad alta.

## 2. Hallazgos en el código

Ordenados por riesgo.

| # | Hallazgo | Evidencia | Acción |
|---|---|---|---|
| H-1 | **Las pruebas no ven los permisos reales (cerrado: DT-118 hecha).** El núcleo se prueba como `postgres`, y `roles_y_migraciones.sh` solo ejercita la autenticación con `svc_django`. | DT-115 pasó 931 pruebas y falló en la pila viva con «permission denied». | **DT-118** (nueva, alta): ejercitar los endpoints internos que escriben como `svc_django`. |
| H-2 | **Los falsos de contrato usan datos ideales.** El falso de T-03 decía `P-318` y C-03 entregaba `1`; los dos lados pasaban sus pruebas. | DT-114. | Hecho para los paros: una prueba une lo que C-03 entrega con lo que C-03 verifica. Regla general: todo id citable que emita una herramienta T-0x se prueba contra `referencias_verificables`. |
| H-3 | **Camino redundante C-05 → C-04.** Usa SA-01, cuya clave privada C-05 no tiene, así que siempre falla cerrado. El outbox ya entrega el diagnóstico. | Logs `diagnostico_no_solicitado` / `sin_token`. | **DT-117, hecha.** Se retiró del lote de producción. Se conserva en el sembrador de demo y Render, donde sí hay clave SA-01 y no hay worker de outbox: la prueba del borrado no aplicaba por completo. |
| H-4 | **Nada detectaba que la base viva divergiera de las migraciones (cerrado: DT-113 hecha).** | DT-113: columnas heredadas daban 500 en `POST /alertas/`. | Guarda que compare las columnas de `information_schema` con los campos de los modelos; DT-113 sigue Parcial. |
| H-5 | **Sin integrar.** 165 commits de la rama no están en `main`. | `git log main..HEAD`. | Integrar por áreas (núcleo, servicios, infra, docs) con `pruebas/integracion_de_ramas.sh`. Requiere push, a decisión del usuario. |
| H-6 | **Ruff completo frente a `lint.sh`.** Con todas las reglas salen 228 I001 (orden de imports), 180 RUF012 (atributos de clase de Django y DRF) y 23 BLE001. | Revisé los 22 `except Exception` del código de producción: todos registran el fallo o son manejadores de log que no pueden fallar hacia fuera. | Sin deuda nueva. I001 se arregla solo; aplicarlo en un commit `style` aparte si se quiere. |
| H-7 | **Tamaño.** El módulo Python más grande es `paros/vistas.py` (298 líneas) y no hay `TODO` ni `FIXME` reales. | `wc -l`, `grep`. | Ninguna. Los archivos grandes de la app siguen en DT-108. |
| H-8 | **Multiempresa.** Las escrituras con `.objects.create(...)` reciben la PYME del token. `PymeQuerySet` bloquea toda lectura, `count`, `exists`, `update` y `delete` sin `.de()`. | `nucleo_comun/pyme.py`. | Ninguna. |

## 3. Hallazgos en la documentación

Corregidos en este cambio, porque AGENTS.md no admite contradicciones:

- **DT-09 y DT-45 decían «falta repinar».** El repinado quedó hecho hoy, la pila está sana y Trivy no encontró nada. Las dos filas pasan a Hecha, con su evidencia en `calidad/iso25012-25040.md` §3.
- **El estado de `docs/tareas.md` era del 2026-12-18.** T-20, T-21, T-25 y T-36 figuraban como Parciales y ya estaban hechas (DT-77, DT-76, DT-32, DT-79). Se añadió T-51.
- **DT-07** sigue Parcial con razón. `correlacion.sh` comprueba la plantilla y el middleware, no la pila viva. Falta enviar el mismo `X-Request-ID` del proxy a un servicio interno y leerlo en los logs de ambos, y eso depende del formato único de DT-82.

## 4. Lo hecho en este ciclo (2026-12-18 y 2026-12-19)

Cada punto lleva su prueba roja previa o su evidencia en §3.

| Área | Cerrado |
|---|---|
| Fiabilidad de servicios | DT-27 (errores de dominio en los puertos), DT-24 (registro de predicciones idempotente), DT-60 (tiempo y tokens por llamada al modelo) |
| Verificación | DT-14 (todas las P-* con prueba o declaración), DT-32 (sin avisos), DT-76 y DT-77 (una sola fuente de versiones y de pruebas), DT-03 parcial (mypy estricto y trinquete de cobertura) |
| Arquitectura | DT-79 (grafo legible y composición tipada) y emisión única de tokens de servicio en el núcleo |
| Defectos del flujo vivo | DT-111 (el diagnóstico nunca se guardaba), DT-112 (TLS estricto de Python 3.14), DT-114, DT-115 y DT-116 (el diagnóstico de C-04 llega a C-03) |
| Operación | DT-09 y DT-45 (imágenes repinadas y escaneadas); base del núcleo reconstruida tras respaldo cifrado (DT-113 parcial) |

## 5. Lo que falta, por quién lo desbloquea

**Decisiones del usuario (Fase C resuelta el 2026-12-19 con DT-57, DT-93, DT-68 parcial, DT-26, DT-110 y el ADR 0063; quedan las de abajo):**
1. Fase C del plan:
   - DT-68: lecturas de solo inserción.
   - DT-93: índice único parcial en C-10.
   - DT-57: restringir `/api/admin/` por IP.
   - DT-21 y DT-87: fuentes de los valores supuestos y del intervalo de 180 días.
   - DT-26: búsqueda de T-04.
   - DT-72: `EdDSA` frente a `Ed25519`.
   - DT-61: búsqueda por id de catálogo.
   - DT-110: fecha del paro.
2. DT-48 (puerto 443 u 8443) y las decisiones D-01 a D-08 (DT-12).
3. Integrar la rama en `main` (H-5).

**Acciones manuales:**
- DT-83: rotar la clave de NIM.
- DT-13, DT-34, DT-53 y T-42: pruebas en un dispositivo con TalkBack y daltonismo; reinstalar la app con la CA nueva.
- DT-42: simulacro de incidente.
- DT-01 y DT-40: primera corrida programada en GitHub.

**Trabajo que puedo hacer yo, en este orden:**
1. **DT-113:** guarda de esquema vivo frente a modelos; después, una corrida limpia del flujo en la próxima ventana de 6 h del lote.
2. **DT-03:** `django-stubs` y `djangorestframework-stubs`, y mypy en el código Django.
3. ~~**DT-37:** atomicidad del lote con una falla inyectada.~~ Hecha el 2026-12-20.
4. **DT-82:** avanzada el 2026-12-21 (toda línea del núcleo lleva `solicitud`; correlación comprobada en vivo). Faltan las líneas de acceso de gunicorn y uvicorn; con eso se cierra también DT-07.
5. **DT-39:** simulacro de restauración de `riesgo`, ahora que la base está viva.
6. **App:** DT-43 (organismos de P2 a P8) y DT-108 (partir archivos al tocarlos).
7. **DT-85:** esperar el parche de orjson; no hay nada que hacer en el código.
