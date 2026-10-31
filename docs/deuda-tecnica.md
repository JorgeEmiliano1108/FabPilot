# Registro de deuda técnica

Registro de la deuda verificada en el código y en la documentación al **2026-10-30**. Solo documenta: no remedia ni afirma conformidad con ninguna norma. Los riesgos de seguridad ya tienen su registro en `arquitectura/seguridad-por-diseno.md` §3 (R-1…R-9) y las brechas del proyecto en `MATRIZ_TRAZABILIDAD.md` §8 (B-01…B-07); aquí se referencian, no se repiten.

**Regla de cierre.** Un ítem se marca hecho solo cuando su criterio de aceptación pasa y el resultado queda registrado en `calidad/iso25012-25040.md` (fecha, versión, valor).

**Prioridad.** Propuesta del autor del registro, pendiente de confirmar por el equipo. Alta: afecta seguridad o la verificación de todo lo demás. Media: afecta calidad o funcionalidad. Baja: mejora sin riesgo inmediato.

## Registro

| ID | Deuda | Evidencia | Norma | Referencia | Criterio de aceptación | Prioridad |
|---|---|---|---|---|---|---|
| DT-01 | Sin commits ni baseline; el CI nunca se ha ejecutado | `.github/workflows/ci.yml` | A03, A08:2025 | R-5 | `pruebas/ci-local.sh` (por crear) reproduce los jobs de `ci.yml` con Podman y termina en 0 | Alta |
| DT-02 | Prueba de alertas rota: importa `aplicaciones.alertas`, que no existe; el CI la excluye con `--ignore` | `nucleo/tests/test_alertas_internas.py` | A01:2025, API1:2023 | R-9 | Sin `--ignore`, `pruebas/ejecutar_nucleo.sh` pasa | Alta |
| DT-03 | Sin ruff, mypy ni cobertura; `lint-imports` fuera de CI y ausente en `nucleo` y `simulador`; sin pre-commit | `servicios/*/pyproject.toml`, `nucleo/pyproject.toml`, `simulador/pyproject.toml`, `app/analysis_options.yaml` | ISO/IEC 25010 mantenibilidad (CQ-09) | — | Los cinco paquetes ejecutan ruff, mypy, `lint-imports` y cobertura con umbral fijado | Media |
| DT-04 | Bloqueo tras 5 intentos anunciado y no implementado; sin throttling DRF; refresh sin rotación ni lista negra; validadores de contraseña incompletos | `nucleo/config/settings.py`, `nucleo/tests/test_autenticacion.py`, `docs/adr/0008-autenticacion-simplejwt.md` | A07:2025, API2:2023, API4:2023 | — | 6.º intento fallido → 429 o bloqueo; refresh usado dos veces → 401; validadores completos | Alta |
| DT-05 | Faltan `SECURE_HSTS_*`, `SESSION_COOKIE_HTTPONLY/SAMESITE` y `CSRF_TRUSTED_ORIGINS`; sin `LOGGING` | `nucleo/config/settings.py` | A02:2025 | — | `manage.py check --deploy` sin avisos | Alta |
| DT-06 | Nginx sin CSP, `X-Frame-Options`, `Referrer-Policy` ni `Permissions-Policy`; límites de tasa sin prueba | `infra/proxy/nginx.conf.tpl` | A02:2025, API4:2023 | — | Prueba que verifica las cabeceras y que devuelve 429 al superar el límite | Alta |
| DT-07 | Sin `X-Request-ID`; el logging estructurado documentado no existe | `infra/proxy/nginx.conf.tpl`, `docs/arquitectura/devops.md` §4 | A09:2025 | R-7 | Mismo ID en proxy y en logs JSON de cada servicio, probado en integración | Alta |
| DT-08 | Tráfico interno en HTTP en la red `app` | `infra/quadlet/*.network`, `docs/adr/0006-token-de-servicio-jwt.md` | A04:2025 | R-1 | TLS entre proxy y servicios; captura sin texto claro | Media |
| DT-09 | Imágenes propias con tag `:dev` sin digest; sin SBOM ni firma; `pip install uv` sin hash; acciones y herramientas del CI sin SHA ni digest; Flutter en `stable` sin versión | `infra/quadlet/*.container`, `nucleo/Containerfile`, `.github/workflows/ci.yml` | A03, A08:2025 | R-5 | Imágenes por digest; SBOM CycloneDX generado; acciones fijadas por SHA | Alta |
| DT-10 | Sin `MemoryMax` ni `PidsLimit` en Quadlet; gunicorn sin timeouts; ruta `%h/FabPilot` fija | `infra/quadlet/*.container`, `nucleo/Containerfile` | API4:2023, ISO/IEC 25010 eficiencia | — | Límites declarados; `pruebas/seguridad/p_s12_contenedores.sh` los verifica | Media |
| DT-11 | Certificado autofirmado y `--inseguro-dev` por defecto en el simulador | `infra/quadlet/simulador.container`, `infra/scripts/secretos.sh` | A04:2025 | R-6 | Unidad de producción sin la bandera; CA documentada | Alta |
| DT-12 | ADR 0003, 0006 y 0010 en propuesta; Matriz §7 desfasada (D-02, D-03, D-04 y D-06 ya cerradas por el código); D-01…D-08 abiertas | `docs/adr/`, `docs/MATRIZ_TRAZABILIDAD.md` §7 | A06:2025 | B-05 | Cada decisión con estado y ADR; B-05 cerrada | Alta |
| DT-13 | Cifrado local (P-S14) sin ejecutar en dispositivo | `docs/adr/0003-cifrado-local-sqlite3-multiple-ciphers.md`, `app/test/datos/local/base_cifrada_test.dart` | MASVS-STORAGE, MASVS-CRYPTO | R-4, B-03 | Spike P-S14 documentado en emulador o dispositivo | Media |
| DT-14 | 19 pruebas del catálogo P-* sin archivo: P-U01, P-U02, P-U03, P-U07, P-I03, P-I04, P-I05, P-E01, P-E02, P-E03, P-S01, P-S06, P-S11, P-S13, P-A01…P-A05 | `docs/MATRIZ_TRAZABILIDAD.md` §4.2 | ISO/IEC 25040 | — | Cada P-* con archivo de prueba o marcado «no aplica» con motivo | Media |
| DT-15 | Requisitos sin criterio de calidad o sin historia; correspondencia con ISO/IEC 25023 sin verificar | `docs/MATRIZ_TRAZABILIDAD.md` §8, `docs/calidad/iso25010.md` §2 | ISO/IEC 25010, 25040 | B-01, B-02, B-04, B-07 | CQ-11…CQ-13 definidos o decisión explícita; historia de RNF-03 creada | Media |
| DT-16 | Sincronización de paros (HU-13) y creación de alertas (HU-05) responden 501 | `nucleo/aplicaciones/paros/vistas.py`, `nucleo/aplicaciones/internos/vistas.py` | RF-13, RF-06 | R-8 | Idempotencia por UUID probada (P-I05); reglas de la Matriz §3.3; P-S06 | Media |
| DT-17 | T-03, T-04 y T-05 lanzan `NotImplementedError`; faltan endpoints en C-03 | `servicios/ms-agentes/src/ms_agentes/adaptadores/salida/clientes_http.py` | LLM05, LLM06:2025 | R-8 | P-S06 y P-A03: T-05 solo crea borradores y revalida monto y repuesto | Media |
| DT-18 | Apps `ordenes`, `notificaciones` y `tablero` vacías; faltan modelos Repuesto, Alerta, Diagnóstico, Orden, Aprobación y Notificación | `nucleo/aplicaciones/ordenes/`, `nucleo/aplicaciones/notificaciones/`, `nucleo/aplicaciones/tablero/` | RF-08…RF-12 | — | Migraciones; aislamiento por PYME (P-S02) y roles (P-S07, P-S10) probados | Media |
| DT-19 | Modelo de predicción placeholder con puntaje en memoria; proveedor LLM sin cerrar | `servicios/ms-prediccion/src/ms_prediccion/adaptadores/salida/modelo_y_almacen.py` | LLM03, LLM04:2025 | D-05 (B-05) | Puntaje persistido; proveedor y versión fijados; P-A01, P-A02 y P-A05 | Media |
| DT-20 | Siete pantallas Flutter en esqueleto; sin `integration_test` | `app/lib/funciones/*/pantalla_*.dart` | MASVS, WCAG 2.2 AA | B-06 | P1–P7 con prueba de widget; P-E01 con tres técnicos | Media |
| DT-21 | Valores supuestos sin fuente: `MAX_VALORES`, `FUTURO_TOLERADO`, `LIMITE_MAXIMO_FILAS`, `MAX_TOKENS`; esquema de condición sin definir (D-T4) | `servicios/ms-telemetria/src/ms_telemetria/dominio/modelos.py`, `servicios/ms-agentes/src/ms_agentes/dominio/limites.py`, `docs/arquitectura/datos.md` §4 | ISO/IEC 25012 exactitud | — | Cada valor con fuente o decisión registrada | Media |

## Orden sugerido

1. Verificación: DT-01, DT-02.
2. Seguridad de autenticación y configuración: DT-04, DT-05, DT-06, DT-07, DT-11.
3. Cadena de suministro: DT-09, DT-10, DT-12.
4. Funcionalidad pendiente: DT-16, DT-17, DT-18, DT-19, DT-20.
5. Evidencia: DT-03, DT-13, DT-14, DT-15, DT-21, y DT-08 cuando exista TLS interno.
