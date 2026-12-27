# OWASP: vista de estado

La fuente de los controles es `../MATRIZ_TRAZABILIDAD.md` §5 (no se duplica aquí). Este documento solo indica **qué evidencia existe hoy**. Listas usadas: Top 10:2025 (web/backend), API Security Top 10:2023, Top 10 for LLM Applications 2025 y MASVS.

Actualizado el 2026-11-30: D-05 cerrada por ADR 0028 (NIM con fallback), RNF-06 con `TrazadorEnLog`, LangSmith fuera de producción y DT-17/DT-19/DT-23/DT-49 cerradas. Antes, el 2026-11-14 (P-S06 parcial, S7a) y el 2026-11-08 (hallazgo A-8, DT-52).

## 1. Pruebas de seguridad y evidencia

| Prueba | Qué verifica | Evidencia hoy |
|---|---|---|
| P-S01 | Tokens y sesión | Servicio: `pruebas/seguridad/falsificacion_jwt.sh` (60 casos con claves reales), `nucleo/tests/test_servicios.py`, `pruebas/seguridad/montajes_de_claves.sh`. Usuario: `nucleo/tests/test_autenticacion.py`, `test_bloqueo_de_acceso.py`, `test_rotacion_de_refresh.py` |
| P-S02 | Aislamiento entre PYMES (404) | `nucleo/tests/test_aislamiento_pyme.py` (máquinas y paros), `test_borradores.py` (borradores y aprobaciones) y `test_alcance_mvp_api.py` (alertas, diagnósticos, componentes, informe). El tablero RF-25 está recortado (Matriz §9.2) |
| P-S04 | Token de dispositivo ajeno → 403 | Pruebas de `ms-telemetria` |
| P-S07 | R-05 y las cuentas de servicio no aprueban (R-04 sí, ADR 0065) | `nucleo/tests/test_decidir_borradores.py`: R-05 recibe 403 y un token de servicio 401, sin cambiar el estado ni escribir decisión ni bitácora. D-33: Administrador (R-04 = antes R-04 + R-02 + R-03) y Técnico (R-04); R-05 queda fuera de la PYME |
| P-S10 | Roles por acción | `nucleo/tests/test_matriz_de_denegacion.py`: todas las rutas existentes clasificadas y probadas por rol, con los roles permitidos generados de la Matriz §6.1; una ruta nueva sin clasificar hace fallar la suite. `test_roles_y_permisos.py` y `test_roles_consolidados.py` añaden casos (D-33) |
| P-S08 | Bitácora solo inserción | `nucleo/tests/test_bitacora_solo_insercion.py`. La restricción se prueba y T-05 ya escribe entradas de agente (DT-49 cerrada el 2026-11-30); `test_herramientas_internas.py` |
| P-S06 | El agente no aprueba; límite de monto | Que ninguna herramienta ni puerto de salida puede aprobar, enviar, pagar, borrar ni editar se prueba en `servicios/ms-agentes/tests/contrato/test_ninguna_herramienta_decide.py` y `tests/unidad/test_limites_y_herramientas.py`. T-05 ya tiene endpoint (DT-17 cerrada el 2026-11-30); el límite de monto sigue sin una prueba específica localizada |
| P-S09 | Solo el proxy expuesto | `pruebas/seguridad/p_s09_puertos.sh` (manual) comprueba que la pila local no expone puertos a la red (ADR 0004). Que `/api/interno/` dé 404 en el proxy, también con rutas disfrazadas, lo prueba `pruebas/seguridad/cabeceras_del_proxy.sh` |
| P-S11 | SAST, dependencias, imágenes, ZAP | Ejecutado **en local** el 2026-11-07 (Semgrep, Trivy, gitleaks; ver `escaneo-2026-11-07.md`). `pip-audit` ejecutado el 2026-11-08 sobre los 4 `uv.lock` (ampliable a 5 el 2026-11-30 con `libs/seguridad_servicio`) (0 vulnerabilidades); ZAP y la auditoría de Dart sin ejecutar (DT-41). El CI de GitHub sí se ejecuta desde el 2026-11-04 (19 corridas hasta el 2026-11-30: 15 fallidas, 4 canceladas; ninguna en verde). La última fallaba en gitleaks: 4 falsos positivos ya suprimidos por huella exacta el 2026-11-30, pendiente de corrida en verde (DT-01) |
| P-S12 | Contenedores sin root | `pruebas/seguridad/p_s12_contenedores.sh` (manual) |
| P-S13 | Secretos en el repositorio | gitleaks en local, sin fugas (una falsa alarma suprimida por huella exacta, ver `.gitleaksignore`); `pruebas/seguridad/claves_de_servicio.sh` busca claves privadas versionadas. La clave de NIM está confinada al Podman secret `nim_api_key` y se lee por archivo: `pruebas/seguridad/p_s13_secretos_nim.sh` (ADR 0028) |
| P-S14 | Cifrado local en dispositivo | Pruebas de Drift en `app/test`; **sin ejecutar en dispositivo** |
| P-A04 | Trazas sin datos personales (RNF-06) | `TrazadorEnLog` por defecto, sin LangSmith en producción; enmascarado de correos y teléfonos antes de la traza y del payload a NIM, y de nombres cuando se inyecta el proveedor. `test_privacidad.py`, `test_grafo.py`, `test_cliente_nim.py` (ADR 0028, ADR 0032) |

Pruebas de seguridad sin identificador en el catálogo de la Matriz:

| Prueba | Qué verifica |
|---|---|
| `pruebas/seguridad/montajes_de_claves.sh` | Cada Quadlet monta solo sus claves Ed25519 (ADR 0006 v2); estática, en `ci-local.sh` |
| `pruebas/seguridad/modo_de_produccion.sh` | Ningún Quadlet activa la memoria ni `MODO=desarrollo` (DT-29); estática, en `ci-local.sh` |
| `pruebas/seguridad/sin_pip.sh` | Las cinco imágenes finales de Python no llevan `pip` (PL-18); en `ci-local.sh --seguridad` |
| `pruebas/seguridad/paridad_ci.sh` | El CI de GitHub ejecuta lo mismo que `ci-local.sh` y el bucle de Trivy no oculta imágenes (AU-1); estática |
| `pruebas/seguridad/cabeceras_del_proxy.sh` | Cabeceras de seguridad, `/api/interno/` sin evasión y límite de ritmo en el proxy real, en un contenedor desechable; en `ci-local.sh --seguridad` y en el CI |
| `pruebas/permisos/generar_matriz_de_acceso.py --comprobar` | Los datos de la matriz de denegación coinciden con la Matriz §6.1; estática, en `ci-local.sh` y en el CI |
| `pruebas/seguridad/base_de_imagenes.sh` | Las cinco imágenes Python usan la misma base y llevan `apt` y `zlib1g` corregidos (PL-19b); en `ci-local.sh --seguridad` y en el CI |
| `nucleo/tests/test_eventos_de_seguridad.py` y `servicios/*/tests/integracion/test_eventos_de_seguridad.py` | Cada 401, 403 y 429 se registra una vez como JSON; sin correo, contraseña ni token en el registro; un 404 no es un evento (S2) |
| `pruebas/seguridad/auditoria_dependencias.sh` | `pip-audit` sobre los cuatro `uv.lock`; necesita red; en `ci-local.sh --seguridad` y en el CI |
| `nucleo/tests/test_importacion_csv_seguridad.py` | P-S18 [propuesto]: la importación del CSV trata el archivo como no confiable: fórmulas y SQL se guardan como texto, una instrucción en la causa no dispara nada, la PYME y las columnas ajenas se rechazan o se ignoran, límites de tamaño y de filas, lo que no es CSV UTF-8 se rechaza, sin 500 (PL-33) |
| `pruebas/seguridad/acciones_por_sha.sh` | Toda acción de GitHub va fijada por SHA completo con su etiqueta (DT-09); estática, en `ci-local.sh` y en el CI |
| `infra/scripts/generar-seguridad.py --comprobar` | El código de seguridad de los servicios sale de `libs/seguridad_servicio/`: una copia editada, ausente o sobrante falla (S2, ADR 0023); estática, en `ci-local.sh` y en el CI |
| `pruebas/seguridad/roles_y_migraciones.sh` | Las tablas nuevas funcionan con el privilegio mínimo real de `svc_django` (PL-08, PL-09); en `ci-local.sh --seguridad` |

## 2. Cobertura por lista

Un control cuenta como «probado» solo si hay una prueba que falla cuando el control se quita.

| Control | Estado | Evidencia y deuda |
|---|---|---|
| A01 Control de acceso, API1 BOLA, API5 BFLA | Parcial | Filtro por PYME probado en máquinas, paros, alertas, bitácora e informe. Permisos por rol probados en todas las rutas existentes (D-33: Administrador R-04 = antes R-04 + R-02 + R-03; Técnico R-04; R-05 fuera de la PYME) |
| A02 Configuración incorrecta | Parcial | Contenedores sin root y de solo lectura (P-S12); cabeceras del proxy y límite de ritmo probados (DT-06). HSTS y cookies seguras en Django/Render (`nucleo/tests/test_hsts.py`), límites `MemoryMax`/`TasksMax` y `--timeout` (`limites_de_recursos.sh`), hardening TLS (`hardening_tls.sh`, `nginx -t` en verde) y claves privadas separadas por proceso en Render (`secretos_por_proceso.sh`). Siguen: CA autofirmada y `--inseguro-dev` (DT-11), puerto 8443 (DT-48) y TLS real de Render no verificado |
| A03, A08 Cadena de suministro | Parcial | Acciones del CI fijadas por SHA completo con guarda (`pruebas/seguridad/acciones_por_sha.sh`) y escaneo programado semanal (`.github/workflows/seguridad-programada.yml`: Semgrep, gitleaks, `pip-audit`, Trivy sobre la app y las 6 imágenes); Trivy sin altos ni críticos en las 6 imágenes el 2026-11-08 y en `app/pubspec.lock` el 2026-11-15 (0 hallazgos; con `archive 3.0.0` sintético falla con 2 altas); digest en 8 de 8 unidades (`infra/imagenes.sha256` + `imagenes_por_digest.sh`, DT-09) y SBOM CycloneDX de 6 imágenes y la app (`pruebas/seguridad/sbom.sh`, publicado como artefacto); CI ejecutado pero sin corrida en verde (DT-01) |
| A04 Fallos criptográficos | Parcial | Tokens de servicio con Ed25519 (ADR 0006 v2). Tráfico interno en HTTP (DT-08); certificado autofirmado y `--inseguro-dev` (DT-11) |
| A05 Inyección | Por diseño, sin prueba específica | ORM de Django y validación de Pydantic; no hay una prueba de inyección |
| A07 Fallos de autenticación, API2 | Parcial | Probados: bloqueo tras 5 intentos, límite de ritmo, rotación de refresh, lista negra y cierre de sesión (PL-08, PL-09). Política de contraseñas completa (DT-04 hecha). Falta el bloqueo en el admin (DT-57). La app verifica la contraseña al reautenticar y el cierre revoca y borra los tokens (DT-50 y DT-51 **cerradas** el 2026-11-16; `flutter test` 153 en verde, incluido el refresco serializado) |
| A09 Registro y alertas | Parcial | Eventos de seguridad en JSON en el núcleo y los servicios, sin datos personales (DT-54 hecha). La bitácora ya registra decisiones humanas y acciones de agente (DT-49 cerrada el 2026-11-30); el formato difiere entre núcleo y servicios y no hay `X-Request-ID` (DT-82, DT-07) |
| A10 Condiciones excepcionales | Parcial | Errores genéricos al cliente (`nucleo_comun/errores.py`). Sin transacciones de negocio (DT-37) |
| API4 Consumo de recursos | Parcial | Límite de ritmo en acceso, refresco y Nginx; límites de memoria/tareas y timeouts declarados (DT-10). Sigue sin paginación en `/maquinas/` (DT-64) y el throttle sigue en caché por proceso (2 workers) |
| LLM01 Inyección de instrucciones | Parcial | Arnés offline `servicios/ms-agentes/tests/contrato/test_evaluacion_inyeccion.py` (6 casos): la causa va dentro de `datos`, una cita inventada termina "incompleto" y la salida no publica Markdown. Falta la prueba con NIM real (DT-70) |
| LLM02 Datos sensibles | Parcial | RNF-06 se cumple con `TrazadorEnLog`: correos y teléfonos enmascarados antes de la traza y del payload a NIM; nombres cuando se inyecta el proveedor (DT-59 sigue abierta en producción); `numero_serie` no cruza el seam (ADR 0032) |
| LLM05 Salida no tratada | No cumple | La salida del modelo se usa sin sanear (DT-61) |
| LLM06 Agencia excesiva | Parcial | Ninguna herramienta puede aprobar; la allowlist de NIM está implementada y probada en `test_cliente_nim.py` (ADR 0028) |
| LLM10 Consumo excesivo | Parcial | Topes entre pasos probados (RNF-07); sin tiempo límite por llamada (DT-60) |
| MASVS | Parcial | STORAGE y CRYPTO probados en laboratorio, no en dispositivo; AUTH con DT-50 y DT-51 corregidos en código, sin ejecutar; NETWORK por diseño |

Proveedor real verificado el 2026-11-23: NIM con fallback y smoke con `poolside/laguna-xs-2.1` (ADR 0028). La evaluación de inyección offline quedó en verde el 2026-11-30; con NIM real sigue pendiente (DT-70) porque no hay credenciales en este entorno.

## 3. Cómo ejecutar

`pruebas/ci-local.sh` (etapas por defecto), `pruebas/ci-local.sh --seguridad` (añade Semgrep, gitleaks, Trivy, `sinpip` y `roles`), `pruebas/ejecutar_nucleo.sh`, `pruebas/ejecutar_servicio.sh <servicio>`, `pruebas/seguridad/*.sh` y `cd app && flutter test`. Semgrep desde un contenedor de Podman puede no alcanzar `semgrep.dev`; se ejecuta con `--network host`.
