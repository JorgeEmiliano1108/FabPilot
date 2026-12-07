# Evidencia de S10 · Hardening y cierre de fase

Fecha: 2026-12-05. Rebanada 36.

## Hardening aplicado

- `CONVERSACION_HABILITADA=false` en producción, junto a `INGESTA_HABILITADA` y `STRIPE_SANDBOX_HABILITADO`. Las tres pantallas/caminos nuevos pueden apagarse sin redesplegar.
- Imágenes C-10 y C-11 reconstruidas con `zlib1g` actualizado (`+deb13u1`); `base_de_imagenes.sh` pasa para los ocho ContextFiles que fijan la misma base.
- SBOM CycloneDX regenerado para ocho imágenes propias y la app; `sbom.sh --comprobar` en orden.
- Línea base `infra/imagenes.sha256` actualizada con C-10, C-11 y C-04.

## Hallazgo corregido con `diagnose`

`base_de_imagenes.sh ms-conocimiento ms-ingesta` falló con `zlib1g 1:1.3.dfsg+really1.3.1-1+b1`, anterior a la versión corregida. Causa: los Containerfiles nuevos copiaban la base sin el `apt-get install --only-upgrade zlib1g` que sí tenían los servicios originales. Corregido y verificado.

## Verificación final (una pasada por suite)

| Suite | Resultado |
|---|---|
| Núcleo | `750 passed` |
| `ms-agentes` | `200 passed`, 1 skipped (NIM real, HITL); import-linter 4/4 |
| `ms-ingesta` | `14 passed` |
| `ms-conocimiento` | `10 passed` |
| Flutter | `231 passed`, `flutter analyze` limpio |
| Dispositivo `ZY22FWT7TP` | AUD-01…04 + AUD-11…15 → 9/9 |
| Arquitectura / trazabilidad / contratos | OK, 34 requisitos, 4 contratos |
| `generar-seguridad.py --comprobar` | 23 archivos |
| Imágenes por digest / SBOM | OK (CONFIG), 9 artefactos |
| E2E pgvector real | «todo en orden … páginas 14 y 15» |

## Límites que siguen HITL

- Allowlist legal de fabricantes y tráfico real a un sitio de fabricante.
- Cuenta y secretos Stripe sandbox para ejecutar un pago con tarjeta de prueba.
- Evaluación con NIM/Qwen real (dataset de 20 páginas y 30 preguntas).
- `latencia_p95_ms` sigue `null` en métricas hasta instrumentar duración C-04→C-03.

## Decisión de calidad posterior

ADR 0054: **RAG primario con CAG selectivo** para mejorar la respuesta; no RAG ni CAG en solitario.
