# OWASP: vista de estado

La fuente de los controles es `../MATRIZ_TRAZABILIDAD.md` §5 (no se duplica aquí). Este documento solo indica **qué evidencia existe hoy**. Listas usadas: Top 10:2025 (web/backend), API Security Top 10:2023, Top 10 for LLM Applications 2025 y MASVS.

## 1. Pruebas de seguridad y evidencia

| Prueba | Qué verifica | Evidencia hoy |
|---|---|---|
| P-S01 | Tokens/sesión | Sin evidencia registrada |
| P-S02 | Aislamiento entre PYMES (404) | `nucleo/tests/test_aislamiento_pyme.py` |
| P-S04 | Token de dispositivo ajeno → 403 | Pruebas de `ms-telemetria` |
| P-S07, P-S10 | Roles por acción | `nucleo/tests/test_roles_y_permisos.py` |
| P-S08 | Bitácora solo inserción | `nucleo/tests/test_bitacora_solo_insercion.py` |
| P-S06 | Agente no aprueba; límite de monto | Sin evidencia (T-05 es esqueleto) |
| P-S09 | Solo el proxy expuesto | `pruebas/seguridad/p_s09_puertos.sh` (manual) |
| P-S11 | SAST, dependencias, imágenes, ZAP | Definido en CI; **no ejecutado** |
| P-S12 | Contenedores sin root | `pruebas/seguridad/p_s12_contenedores.sh` (manual) |
| P-S13 | Secretos en el repositorio | gitleaks en CI; **no ejecutado** |
| P-S14 | Cifrado local en dispositivo | Pruebas de Drift en `app/test`; **sin ejecutar en dispositivo** |

## 2. Cobertura por lista

| Lista | Estado |
|---|---|
| Top 10:2025 / API 2023 | Controles A01, A05, A07, A09, A10, API1, API3, API5 implementados y probados en el núcleo y telemetría. A03 y A08 (cadena de suministro) dependen del CI. |
| LLM 2025 | Controles de LLM01, LLM05, LLM06, LLM09, LLM10 con pruebas contra modelo simulado; LLM08 no aplica. Sin evaluación con un proveedor real (D-05 abierta). |
| MASVS | STORAGE/CRYPTO probados en laboratorio, no en dispositivo; AUTH y NETWORK por diseño. |

## 3. Cómo ejecutar

`pruebas/ejecutar_nucleo.sh`, `pruebas/ejecutar_servicio.sh <servicio>`, `pruebas/seguridad/*.sh`, `cd app && flutter test`. Nota: `ejecutar_nucleo.sh` falla hoy por `test_alertas_internas.py` (ver `seguridad-por-diseno.md` R-9); usar `--ignore=tests/test_alertas_internas.py` mientras tanto.
