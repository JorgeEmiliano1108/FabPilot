# Sprint Review + Retrospective — 30-nov-2026 (borrador)

Preparado el 27-nov-2026 para la revisión prevista del 30-nov. Los recuentos de esta tabla son los declarados en las evidencias enlazadas; la consolidación final se hace en la sesión del 30-nov (ADR 0035). No presentar como cierre hasta esa fecha.

## Alcance entregado (verificado)

| Capacidad | Evidencia |
|---|---|
| Autenticación, aislamiento por PYME y denegación por defecto | `pruebas/ejecutar_nucleo.sh` → 396 passed |
| Puntaje de riesgo con red neuronal versionada y `sin_evidencia` | `pruebas/ejecutar_servicio.sh ms-prediccion` → 86 passed; `modelos/riesgo-v1.meta.json` |
| Alerta interna, T-03/T-04/T-05, bitácora de agente | `docs/contratos/nucleo.openapi.yaml`; `test_alertas_internas.py`, `test_herramientas_internas.py` |
| NIM con fallback, allowlist, enmascarado y secreto por archivo | `pruebas/ejecutar_servicio.sh ms-agentes` → 161 passed; `test_cliente_nim.py`, `p_s13_secretos_nim.sh`; smoke real 2026-11-23 con `poolside/laguna-xs-2.1` (226 tokens, IDs citados válidos) |
| AG-05 + T-06 + catálogo semilla + stub | `test_t06_buscador_de_fichas.py`, ADR 0030/0031 |
| CRUD de componentes/repuestos, panel por PYME, bitácora técnica, historial e informe Markdown | `test_alcance_mvp_api.py`, `test_matriz_de_denegacion.py`, ADR 0033/0034 |
| Recorrido de punta a punta en backend | `nucleo/tests/test_e2e_recorrido.py` → passed |
| Contratos congelados | `pruebas/contratos_congelados.sh` → 4 sin deriva |
| entorno Flutter/Dart y app | Flutter 3.47.4 / Dart 3.13.3; JDK 21 local; licencias Android aceptadas; `flutter analyze` limpio; `flutter test` → 191 passed en `area/app` el 2026-11-27 (incluye usabilidad y componentes nuevos); P1–P5 + componentes/bitácora/historial/informe implementados; APK release firmado con keystore de desarrollo (`apksigner verify` en verde) |
| Ingesta y simulador | `ms-telemetria` 102 passed, `simulador` 5 passed |

## Demo E2E (comandos reproducibles)

```bash
pruebas/ejecutar_nucleo.sh tests/test_e2e_recorrido.py   # login → paro → alerta → borrador → aprobación R-01 → bitácora → informe
pruebas/ejecutar_servicio.sh ms-prediccion               # red neuronal y correlación con la rampa
pruebas/ejecutar_servicio.sh ms-agentes                  # NIM (mock), fallback, T-01…T-06, AG-05
pruebas/ejecutar_servicio.sh ms-telemetria               # ingesta
pruebas/contratos_congelados.sh                          # contratos sin deriva
pruebas/seguridad/p_s13_secretos_nim.sh                  # API key confinada a Podman secret
```

## No verificado en esta entrega

Ver `docs/MATRIZ_TRAZABILIDAD.md` §9.3: tablero O-01…O-04, scraping, RNF-08, 443/red interna, GPU, RPO/RTO y LangSmith. Cada uno con dueño y justificación. La llamada real a NIM quedó verificada el 2026-11-23; las pantallas y el APK firmado el 25-nov-2026; la ejecución en dispositivo real el 26-nov-2026 (`docs/seguridad/evidencia-apk.md`).

## Retrospective

| Pregunta | Resultado |
|---|---|
|Qué funcionó|Slices verticales, contratos congelados en T0, TDD con una prueba por comportamiento, matriz de denegación como red de seguridad ante rutas nuevas|
|Qué falló|La primera versión del dataset dio recall 0.744 y hubo que calibrar el umbral de detección; la evidencia de NIM (23-nov) y de Flutter (25/26-nov) se consiguió fuera de las fechas previstas, por lo que hubo que reconciliar recuentos entre documentos|
|Acción con dueño|Ingeniero frontend: consolidar el recuento final de pruebas de la app en la Matriz §9; Responsable de producto: rotar la clave NIM antes del despliegue de la demo; DevOps: decidir cómo se siembra la demo en Render sin SSH (ADR 0040) y exponer 443 e interna la red `borde`|
