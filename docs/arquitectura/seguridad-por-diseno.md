# Seguridad por diseño

Resume cómo la arquitectura incorpora seguridad desde el diseño, no como capa posterior. Los controles detallados por riesgo están en `../MATRIZ_TRAZABILIDAD.md` §5 (OWASP) y §6 (privilegio mínimo); las amenazas en `flujo-de-datos.md`. Este documento no afirma conformidad con ninguna norma.

## 1. Principios y dónde se aplican

| Principio | Decisión de diseño | Evidencia |
|---|---|---|
| Privilegio mínimo | Roles humanos R-01…R-05 y cuentas de servicio SA-01…SA-05 con alcance (`scope`) y PYME en el token; cada base tiene su propio rol de BD | Matriz §6; `infra/postgres/init-servicio.sh`; `pruebas/seguridad/aislamiento_bd.sh` |
| Denegar por defecto | `roles_por_accion` en cada vista; endpoints internos con lista de cuentas permitidas | `nucleo/nucleo_comun/permisos.py`; `adaptadores/entrada/seguridad.py` |
| Defensa en profundidad | Proxy → autenticación → permiso por rol → filtro por PYME → restricción en BD (bitácora solo inserción impuesta por migración) | Matriz §5.1; `nucleo/aplicaciones/bitacora/migrations` |
| Segmentación | Cinco redes Podman; bases solo en su red. **Objetivo:** solo `ms-agentes` sale a internet; hoy `borde` también tiene salida (proxy y simulador, DT-46) | `infra/quadlet/*.network`, `devops.md` §2 |
| Superficie mínima | Solo `/api` e `/ingesta` por el proxy; sin `/docs` ni `/openapi.json` en FastAPI; admin de Django deshabilitado por defecto | `principal.py` de cada servicio; ADR 0010 |
| Falla segura | Errores genéricos al cliente, detalle en logs; si el LLM falla, el resultado es `incompleto`, no un diagnóstico inventado | `manejador_generico`; Matriz LLM09 |
| Validación en el borde | Pydantic `extra="forbid"`, valores finitos, tiempo no futuro; serializadores DRF con campos explícitos | `datos.md` §4 |
| Humano en el circuito | Ninguna herramienta de agente aprueba, envía o paga; T-05 solo crea borradores | Matriz §6.3, LLM06 |
| Aislamiento de ejecución | Contenedores sin root, raíz de solo lectura, `DropCapability=ALL`, `NoNewPrivileges` | `infra/quadlet/*.container`; `p_s12_contenedores.sh` |
| Secretos fuera del código | Podman secrets; variables `*_FILE` leídas al arrancar | `secretos.sh`; `arranque/config.py` |
| Datos mínimos al LLM | Solo IDs y datos técnicos; enmascarar antes de trazas | Matriz LLM02 |

## 2. Fronteras de confianza

Definidas en `flujo-de-datos.md` §1–2: Internet/dispositivo → proxy; proxy → red `app`; servicios → bases; `ms-agentes` → proveedores externos. Cada cruce tiene autenticación y validación propias; nada interno confía en que la red sea de confianza, aunque hoy el tráfico en `app` va en HTTP (R-1).

## 3. Registro de riesgos residuales

Origen: `flujo-de-datos.md` §4. Aquí se añaden severidad, responsable propuesto y condición de cierre. **Severidad y plazos son propuestas del autor del documento, no decisiones del equipo.**

| # | Riesgo | Severidad (prop.) | Condición de cierre | Prueba |
|---|---|---|---|---|
| R-1 | Tráfico interno sin cifrar en red `app` | Media | TLS/mTLS entre servicios | P-S09 + captura |
| R-2 | Salida de C-04 sin filtro por destino | Media | Proxy de salida con lista blanca | Prueba de destino no permitido |
| R-3 | Admin de Django amplía superficie | Baja | Deshabilitado en producción, verificado | P-S09 |
| R-4 | Cifrado local sin probar en dispositivo | Media | P-S14 ejecutada en dispositivo | P-S14 |
| R-5 | Sin escaneo automático de dependencias, imágenes ni secretos | Alta | CI de `.github/workflows/ci.yml` ejecutándose en verde | P-S11, P-S13 |
| R-6 | Certificado autofirmado y `--inseguro-dev` | Media | CA real; bandera ausente fuera de desarrollo | Revisión de unidades Quadlet |
| R-7 | ~~Sin `X-Request-ID` de correlación~~ (cerrado en S3 el 2026-11-18: ID autoritativo en el proxy, validado y propagado por cada servicio, en todas las líneas JSON; `p_s21_correlacion.sh`; ADR 0024) | Baja | — | Prueba de integración |
| R-8 | Endpoints de alertas, sincronización y herramientas T-03…T-05 son esqueletos 501 | Media | HU-05, HU-13 implementadas con pruebas | P-I05, P-S06 |
| R-9 | El control del endpoint de alertas no tiene prueba válida: `test_alertas_internas.py` ya no rompe la recolección (DT-02) pero es `xfail` estricto hasta que exista la app `alertas` | Media | Crear la app `alertas` (DT-16) y quitar la marca | `pruebas/ejecutar_nucleo.sh` sin `xfail` |

La deuda que no es de seguridad (calidad, funcionalidad, pruebas) está en `../deuda-tecnica.md`; allí se referencian R-1…R-9 sin repetirlos.

## 4. Revisión

Revisar este registro al cerrar cada sprint y antes de la v0.1.0 (regla de liberación: CQ-06, CQ-07 y CQ-08 en su umbral, `devops.md` §5).
